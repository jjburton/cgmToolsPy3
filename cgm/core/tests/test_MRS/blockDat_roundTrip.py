"""
------------------------------------------
blockDat_roundTrip: cgm.core.tests.test_MRS.blockDat_roundTrip
Website : https://github.com/jjburton/cgmTools/wiki
------------------------------------------

Builds a rigBlock, makes authored edits at define, form and prerig, rebuilds it through every blockDat path
(reopen, dupSame, dupNew, scene, file, rebuild, mirror) and reports what did not survive, by role.

Not a unittest and not in cgmTests._d_modules on purpose: that runner opens a new scene with no unsaved check.

    import cgm.core.tests.test_MRS.blockDat_roundTrip as RT
    RT.run()                                    # quick: the limb known-bad case
    RT.run(blockTypes='limb')                   # every limb case
    RT.run(blockTypes='all')                    # everything
    RT.run(cases='limb.default', paths=['reopen', 'scene'])

It opens new scenes. It refuses to start when the open scene has unsaved changes, unless discardUnsaved=True.

Layers: recorder (snapshot_*), edits (edits_*), compare (compare_*), paths (path_*), runner. All of those are the same for
every block type. Only the case table (_d_types / _l_cases) knows about a block type.
------------------------------------------
"""
__version__ = '1.5.12292026'

# IMPORTS ====================================================================
import math
import os
import re
import shutil
import tempfile
import time
import traceback
import zlib
import logging

import maya.cmds as mc
import maya.api.OpenMaya as OM2

from Red9.core import Red9_Meta as r9Meta
from cgm.core import cgm_General as cgmGEN
from cgm.core import cgm_Meta as cgmMeta
from cgm.core.classes import GuiFactory as cgmUI
from cgm.core.lib import attribute_utils as ATTR
from cgm.core.mrs import MRSDat as MRSDAT
from cgm.core.mrs.lib import block_utils as BLOCKUTILS
from cgm.core.mrs.lib import shared_dat as BLOCKSHARE

# LOGGING ====================================================================
log = logging.getLogger(__name__.split('.')[-1])
log.setLevel(logging.INFO)

# CONSTANTS ==================================================================
_l_states = ['define', 'form', 'prerig']

_d_groups = {'t': ('tx', 'ty', 'tz'),
             'r': ('rx', 'ry', 'rz'),
             's': ('sx', 'sy', 'sz')}
_d_groupParent = {'t': 'translate', 'r': 'rotate', 's': 'scale'}

# Walking past one of these leaves the block, so the link is recorded and not followed
_l_outsideClasses = ('cgmRigBlock', 'cgmRigModule', 'cgmRigPuppet', 'cgmMasterNull')

# These lists repeat nodes that other links name better, so they are followed last and only name what nothing else reached
_l_lateLinks = ('shaperHandles', 'defineHandles', 'ikOrientHandle')

_l_tagAttrs = ('cgmName', 'cgmType', 'cgmDirection', 'cgmPosition', 'cgmIterator', 'handleTag', 'mClass')

# Bookkeeping, not block data
_l_skipAttrs = ('blockDat', 'mClass', 'mClassGrp', 'mNodeID', 'UUID', 'mSystemRoot', 'attributeAliasList')

_TOL_ROT = .05     # degrees
_TOL_SCALE = .001
_TOL_ATTR = .0001


# RECORDER ===================================================================
# The recorder reads with plain mc and OM2 on node paths, not meta. It has to be a pure read: wrapping a node in meta can
# add attrs to it, and it visits hundreds of nodes, several times per case. What it returns is plain data, because the
# scene is reopened between the records that get compared.
def _natural(text):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', text)]


def _uuid(node):
    return mc.ls(node, uuid=True)[0]


def _tag(node, attr):
    if not mc.attributeQuery(attr, node=node, exists=True):
        return None
    if mc.getAttr('{0}.{1}'.format(node, attr), type=True) == 'message':
        return None  # ...some tags, cgmName for one, can be a link to a node. _links_get records those
    return mc.getAttr('{0}.{1}'.format(node, attr))


def _is_lateLink(attr):
    return re.sub(r'_\d+$', '', attr) in _l_lateLinks


def _is_outside(node):
    return (_tag(node, 'mClass') or '') in _l_outsideClasses


def _links_get(node):
    """[(attr, long name of the linked node)] for every user message attr that has something plugged in."""
    l_flat = mc.listConnections(node, s=True, d=False, c=True, p=True, sh=True) or []
    if not l_flat:
        return []
    l_user = set(mc.listAttr(node, ud=True) or [])
    l_links = []
    for plug, source in zip(l_flat[::2], l_flat[1::2]):
        if not source.endswith('.message'):
            continue
        attr = plug.split('.', 1)[1]
        if attr.split('.')[0].split('[')[0] not in l_user:
            continue
        l_links.append((attr, mc.ls(source.rsplit('.', 1)[0], long=True)[0]))
    return sorted(l_links, key=lambda pair: _natural(pair[0]))


def _channel_state(node, attr, group):
    plug = '{0}.{1}'.format(node, attr)
    # Connections first: Maya calls a constrained channel settable, but what is set there does not last
    for p in (plug, '{0}.{1}'.format(node, _d_groupParent[group])):
        if mc.connectionInfo(p, isDestination=True):
            return 'driven'
    return 'free' if mc.getAttr(plug, settable=True) else 'locked'


def _userAttrs_get(node):
    """{attr: {'value', 'type', 'state', 'keyable'}} for the user attrs that hold a value. Messages are links, not values."""
    d_attrs = {}
    for attr in mc.listAttr(node, ud=True) or []:
        if attr in _l_skipAttrs or '.' in attr:
            continue
        plug = '{0}.{1}'.format(node, attr)
        try:
            _type = mc.getAttr(plug, type=True)
            if _type in ('message', 'TdataCompound', 'double3', 'float3', 'long3', 'double2', 'float2'):
                continue  # ...children of a compound are listed on their own
            value = mc.getAttr(plug, asString=True) if _type == 'enum' else mc.getAttr(plug)
        except Exception:
            continue  # ...multi and data attrs that cannot be read as one value
        if mc.connectionInfo(plug, isDestination=True):
            state = 'driven'
        else:
            state = 'free' if mc.getAttr(plug, settable=True) else 'locked'
        d_attrs[attr] = {'value': value, 'type': _type, 'state': state,
                         'keyable': mc.getAttr(plug, keyable=True)}
    return d_attrs


def _geo_get(shape):
    """Points in object space. 'authored' is False when history makes the shape, so its points are not saved data."""
    _type = mc.nodeType(shape)
    d_geo = {'type': _type, 'authored': False, 'points': None, 'count': None}
    d_input = {'nurbsCurve': 'create', 'mesh': 'inMesh', 'nurbsSurface': 'create'}
    if _type not in d_input:
        return d_geo
    d_geo['authored'] = not mc.connectionInfo('{0}.{1}'.format(shape, d_input[_type]), isDestination=True)

    mPath = OM2.MSelectionList().add(shape).getDagPath(0)
    try:
        if _type == 'nurbsCurve':
            l_points = OM2.MFnNurbsCurve(mPath).cvPositions(OM2.MSpace.kObject)
        elif _type == 'mesh':
            l_points = OM2.MFnMesh(mPath).getPoints(OM2.MSpace.kObject)
        else:
            l_points = OM2.MFnNurbsSurface(mPath).cvPositions(OM2.MSpace.kObject)
    except RuntimeError:
        l_points = []  # ...history that makes nothing leaves a shape with no geometry. The eye pupil surface does this
    d_geo['count'] = len(l_points)
    if d_geo['authored']:
        d_geo['points'] = [(p.x, p.y, p.z) for p in l_points]
    return d_geo


def _is_pickable(node, d_cache):
    """
    False when an artist cannot click it: the node or a parent is template or reference display, or is hidden for good.

    Hidden or locked by a connection still counts as pickable. That is a display toggle on the block, and the handle is real.
    """
    l_parts = node.split('|')
    for i in range(2, len(l_parts) + 1):
        path = '|'.join(l_parts[:i])
        if path not in d_cache:
            d_cache[path] = not (mc.getAttr(path + '.template')
                                 or (mc.getAttr(path + '.overrideEnabled')
                                     and mc.getAttr(path + '.overrideDisplayType')
                                     and not mc.connectionInfo(path + '.overrideDisplayType', isDestination=True))
                                 or (not mc.getAttr(path + '.visibility')
                                     and not mc.connectionInfo(path + '.visibility', isDestination=True)))
        if not d_cache[path]:
            return False
    return True


def _node_record(node, role, mInverse, d_pickCache):
    l_inherited = mc.nodeType(node, inherited=True) or []
    d_node = {'role': role,
              'path': node,
              'type': mc.nodeType(node),
              'transform': 'transform' in l_inherited,
              'tags': dict([(a, _tag(node, a)) for a in _l_tagAttrs]),
              'user': _userAttrs_get(node),
              'links': {},
              'outside': {},
              'channels': {},
              'geo': [],
              'pickable': False,
              'world': None,
              'relative': None}
    if d_node['tags'].get('handleTag'):
        d_node['role'] = '{0}<{1}>'.format(role, d_node['tags']['handleTag'])

    if 'shape' in l_inherited:
        d_node['geo'] = [_geo_get(node)]
        return d_node
    if not d_node['transform']:
        return d_node

    for group, l_attrs in _d_groups.items():
        for attr in l_attrs:
            d_node['channels'][attr] = {'value': mc.getAttr('{0}.{1}'.format(node, attr)),
                                        'state': _channel_state(node, attr, group)}
    d_node['rotateOrder'] = mc.getAttr(node + '.rotateOrder')

    mWorld = OM2.MMatrix(mc.getAttr(node + '.worldMatrix[0]'))
    d_node['world'] = list(mWorld)
    d_node['relative'] = list(mWorld * mInverse)

    l_shapes = mc.listRelatives(node, shapes=True, noIntermediate=True, fullPath=True) or []
    d_node['geo'] = [_geo_get(s) for s in l_shapes]
    d_node['pickable'] = bool(l_shapes) and _is_pickable(node, d_pickCache) and any(
        [_is_pickable(s, d_pickCache) for s in l_shapes])
    return d_node


def _is_builtSurface(d_node):
    """Every shape is a surface made by history (loft mesh and the like). Nothing on it is authored."""
    return bool(d_node['geo']) and all([g['type'] in ('mesh', 'nurbsSurface') and not g['authored']
                                        for g in d_node['geo']])


def _has_freeChannel(d_node):
    return any([c['state'] == 'free' for c in d_node['channels'].values()])


def snapshot_get(mBlock):
    """
    Record a block by walking its message links breadth first.

    controls_get is only used to list what today's code would see. It never decides what is recorded.

    :returns
        dict - root(uuid), nodes{uuid: record}, order[uuid], unwired[uuid], controls[role], size(float)
    """
    block = mc.ls(mBlock.mNode, long=True)[0]
    root = _uuid(block)
    mInverse = OM2.MMatrix(mc.getAttr(block + '.worldInverseMatrix[0]'))
    d_pickCache = {}
    d_nodes, l_order, d_uuidByPath = {}, [], {}
    l_queue, l_late = [(block, 'block')], []

    while l_queue or l_late:
        node, role = l_queue.pop(0) if l_queue else l_late.pop(0)
        uid = _uuid(node)
        if uid in d_nodes:
            continue
        d_node = _node_record(node, role, mInverse, d_pickCache)
        d_nodes[uid] = d_node
        d_uuidByPath[node] = uid
        l_order.append(uid)
        l_links = _links_get(node)
        d_betterNames = {}
        if uid == root:
            # A block's prerigHandles entry is only a place in a list. Where prerigNull also links the node, that says what it is
            for attr, target in l_links:
                if attr == 'prerigNull':
                    d_betterNames = dict([(t, 'prerigNull.' + a) for a, t in reversed(_links_get(target))])
        for attr, target in l_links:
            uidTarget = _uuid(target)
            if uidTarget != root and _is_outside(target):
                d_node['outside'][attr] = target.split('|')[-1]
                continue
            d_node['links'][attr] = uidTarget
            l_next = l_late if _is_lateLink(attr) else l_queue
            if uid != root:
                roleTarget = '{0}.{1}'.format(role, attr)
            else:
                roleTarget = d_betterNames.get(target, attr) if attr.startswith('prerigHandles_') else attr
            l_next.append((target, roleTarget))

    # The block has no parent to be relative to that matters, so it is compared in world
    d_nodes[root]['relative'] = d_nodes[root]['world']

    l_unwired = _unwired_get(block, d_nodes, d_uuidByPath, mInverse, d_pickCache)

    l_controls = []
    try:
        for mObj in BLOCKUTILS.controls_get(mBlock, define=True, form=True, prerig=True) or []:
            uid = _uuid(mObj.mNode)
            l_controls.append(d_nodes[uid]['role'] if uid in d_nodes else mObj.p_nameShort)
    except Exception as err:
        l_controls = ['controls_get failed: {0}'.format(err)]

    return {'root': root, 'nodes': d_nodes, 'order': l_order, 'unwired': l_unwired,
            'controls': l_controls, 'size': _blockSize_get(block), 'name': block.split('|')[-1],
            'state': _tag(block, 'blockState')}


def _unwired_get(block, d_nodes, d_uuidByPath, mInverse, d_pickCache):
    """Add free transforms with shapes that no link reaches. Role = nearest wired parent >> type # order."""
    l_roots = [block]
    for path in sorted(d_uuidByPath):
        if d_nodes[d_uuidByPath[path]]['transform'] and not any([path == r or path.startswith(r + '|') for r in l_roots]):
            l_roots.append(path)

    l_unwired, d_counts, l_skipRoots = [], {}, []
    for r in l_roots:
        # ...listRelatives gives the deepest first. Reversed, a child block is met before what is under it
        for node in reversed(mc.listRelatives(r, allDescendents=True, type='transform', fullPath=True) or []):
            if node in d_uuidByPath or any([node.startswith(s + '|') for s in l_skipRoots]):
                continue
            if _is_outside(node):
                l_skipRoots.append(node)
                continue
            if not mc.listRelatives(node, shapes=True, noIntermediate=True):
                continue
            d_node = _node_record(node, '', mInverse, d_pickCache)
            if _is_builtSurface(d_node) or not _has_freeChannel(d_node):
                continue
            parent = node.rsplit('|', 1)[0]
            while parent and parent not in d_uuidByPath:
                parent = parent.rsplit('|', 1)[0]
            uidParent = d_uuidByPath.get(parent)
            kind = d_node['tags'].get('cgmType') or d_node['geo'][0]['type']
            idx = d_counts.get((uidParent, kind), 0)
            d_counts[(uidParent, kind)] = idx + 1
            d_node['unwiredKey'] = (uidParent, kind, idx)
            d_node['role'] = '{0}>>{1}#{2}'.format(d_nodes[uidParent]['role'] if uidParent else '?', kind, idx)
            uid = _uuid(node)
            d_nodes[uid] = d_node
            l_unwired.append(uid)
    return l_unwired


def _blockSize_get(block):
    """Largest baseSize value, else the largest side of the bounding box. Offsets and tolerances scale with it."""
    l_size = []
    if mc.attributeQuery('baseSize', node=block, exists=True):
        value = mc.getAttr(block + '.baseSize')
        l_size = value[0] if isinstance(value, list) else [value]
    size = max([abs(v) for v in l_size] or [0])
    if size < .001:
        bb = mc.exactWorldBoundingBox(block)
        size = max([bb[i + 3] - bb[i] for i in range(3)])
    return max(size, .001)


# EDITS ======================================================================
def edits_make(mBlock, d_snap, l_done, l_derived, editBlock=False):
    """
    Move, rotate, scale and reshape every handle an artist could click, by amounts taken from a hash of its role.

    :parameters
        l_done | uuids already edited at an earlier state. Appended to.
        l_derived | regex list from the case table: roles the build owns. Never edited.

    :returns
        {uuid: {'role', 'set': {attr: value}, 'cv': (shape index, cv index, point), 'stuck': [attr]}}
    """
    size = d_snap['size']
    d_edits = {}
    for uid in d_snap['order'] + d_snap['unwired']:
        d_node = d_snap['nodes'][uid]
        role = d_node['role']
        if uid in l_done or not d_node['transform'] or not d_node['geo']:
            continue
        if uid == d_snap['root']:
            if not editBlock:
                continue
        elif not d_node['pickable'] or _is_builtSurface(d_node) or role_isDerived(role, l_derived):
            continue

        node = mc.ls(uid, long=True)[0]
        seed = zlib.crc32(role.encode('utf-8'))
        d_set = {}

        def freeAttrs(group):
            return [a for a in _d_groups[group] if d_node['channels'][a]['state'] == 'free']

        def spread(i):
            """-1 to 1, never near 0, different for each i"""
            v = ((seed >> (i * 3)) & 7) / 7.0
            return (.4 + .6 * v) * (1 if (seed >> (i + 20)) & 1 else -1)

        for i, attr in enumerate(freeAttrs('t')):
            d_set[attr] = d_node['channels'][attr]['value'] + size * .03 * spread(i)

        # A loft curve whose rotate adds up to 0 or whose scale multiplies to 1 is dropped by today's loader. Half of them get that
        cancels = 'loftCurve' in role.split('.')[-1] and seed % 2 and len(freeAttrs('r')) == 3 and len(
            freeAttrs('s')) == 3
        if cancels:
            d_set.update({'rx': 10.0, 'ry': -10.0, 'rz': 0.0, 'sx': 1.25, 'sy': .8, 'sz': 1.0})
        else:
            for i, attr in enumerate(freeAttrs('r')):
                d_set[attr] = d_node['channels'][attr]['value'] + 8.0 * spread(i + 3)
            for i, attr in enumerate(freeAttrs('s')):
                if uid != d_snap['root']:
                    d_set[attr] = d_node['channels'][attr]['value'] * (1.0 + .12 * spread(i + 5))

        if uid != d_snap['root']:
            for attr, d_attr in d_node['user'].items():
                if d_attr['state'] == 'free' and d_attr['keyable'] and d_attr['type'] in ('double', 'float',
                                                                                         'doubleLinear'):
                    d_set[attr] = _nudge_get(node, attr, d_attr['value'])

        d_edit = {'role': role, 'set': {}, 'cv': None, 'stuck': []}
        for attr, value in d_set.items():
            try:
                mc.setAttr('{0}.{1}'.format(node, attr), value)
                d_edit['set'][attr] = value
            except Exception as err:
                log.warning('edit refused | {0}.{1} | {2}'.format(role, attr, err))

        for i, d_geo in enumerate(d_node['geo']):
            if uid != d_snap['root'] and d_geo['type'] == 'nurbsCurve' and d_geo['authored'] and d_geo['count']:
                shape = mc.listRelatives(node, shapes=True, noIntermediate=True, fullPath=True)[i]
                # ...cvPositions repeats the overlapping CVs of a closed curve, cv[*] does not
                idx = seed % len(mc.ls(shape + '.cv[*]', flatten=True))
                cv = '{0}.cv[{1}]'.format(shape, idx)
                # ...many handles are a small curve under a large scale, so the step is sized in world and divided down
                l_lengths = _matrix_parts(d_node['world'])[2]
                try:
                    l_point = mc.xform(cv, q=True, objectSpace=True, translation=True)
                    mc.xform(cv, objectSpace=True, translation=[v + size * step / max(length, .0001) for v, step, length
                                                                in zip(l_point, (.04, .03, .02), l_lengths)])
                    d_edit['cv'] = (i, idx)
                except Exception as err:
                    log.warning('edit refused | {0}.cv[{1}] | {2}'.format(role, idx, err))
                break
        if d_edit['set'] or d_edit['cv']:
            d_edits[uid] = d_edit
            l_done.append(uid)

    # Read back at the end: a later edit can push an earlier one
    for uid, d_edit in d_edits.items():
        node = mc.ls(uid, long=True)[0]
        for attr, value in d_edit['set'].items():
            if abs(mc.getAttr('{0}.{1}'.format(node, attr)) - value) > .001:
                d_edit['stuck'].append(attr)
    return d_edits


def _nudge_get(node, attr, value):
    """A small step that stays inside the attr's min and max."""
    vMin = mc.attributeQuery(attr, node=node, minimum=True)[0] if mc.attributeQuery(attr, node=node, minExists=True) else None
    vMax = mc.attributeQuery(attr, node=node, maximum=True)[0] if mc.attributeQuery(attr, node=node, maxExists=True) else None
    step = (vMax - vMin) * .05 if vMin is not None and vMax is not None else max(abs(value) * .05, .05)
    if vMax is not None and value + step > vMax:
        return max(value - step, vMin) if vMin is not None else value - step
    return value + step


def role_isDerived(role, l_derived):
    return any([re.search(p, role) for p in l_derived])


# COMPARE ====================================================================
def _dist(a, b):
    return sum([(x - y) ** 2 for x, y in zip(a, b)]) ** .5


def _matrix_parts(l_matrix):
    """position, unit axes, axis lengths"""
    pos = l_matrix[12:15]
    l_axes, l_lengths = [], []
    for i in range(3):
        row = l_matrix[i * 4:i * 4 + 3]
        length = _dist(row, (0, 0, 0))
        l_lengths.append(length)
        l_axes.append([v / length for v in row] if length > 1e-9 else [0, 0, 0])
    return pos, l_axes, l_lengths


def _matrix_diff(a, b):
    """{'t': distance, 'r': largest axis angle in degrees, 's': largest axis length change}"""
    posA, axesA, lenA = _matrix_parts(a)
    posB, axesB, lenB = _matrix_parts(b)
    # ...chord length to angle: steady for small angles, where acos of a dot product is not
    angle = max([OM2.MAngle(2.0 * math.asin(min(1.0, _dist(x, y) / 2.0))).asDegrees() for x, y in zip(axesA, axesB)])
    return {'t': _dist(posA, posB), 'r': angle, 's': max([abs(x - y) for x, y in zip(lenA, lenB)])}


def _points_move(l_points, l_matrix):
    mMatrix = OM2.MMatrix(l_matrix)
    l_out = []
    for p in l_points:
        m = OM2.MPoint(p[0], p[1], p[2]) * mMatrix
        l_out.append((m.x, m.y, m.z))
    return l_out


def snapshots_pair(d_a, d_b):
    """
    Match the nodes of two snapshots by walking both sets of links together from the block.

    A node is matched by any link that survived, so one lost link does not lose the node. What is left is matched by a
    tag that is unique on both sides, then unwired nodes by their matched parent.
    """
    d_pairs = {d_a['root']: d_b['root']}
    l_used = set(d_pairs.values())
    l_queue, l_late = [d_a['root']], []

    while l_queue or l_late:
        if l_queue:
            uid = l_queue.pop(0)
            d_linksA = d_a['nodes'][uid]['links']
            d_linksB = d_b['nodes'][d_pairs[uid]]['links']
            l_attrs = sorted(d_linksA, key=_natural)
            l_late += [(uid, attr) for attr in l_attrs if _is_lateLink(attr)]
            l_links = [(d_linksA[attr], d_linksB.get(attr)) for attr in l_attrs if not _is_lateLink(attr)]
        else:
            uid, attr = l_late.pop(0)
            l_links = [(d_a['nodes'][uid]['links'][attr], d_b['nodes'][d_pairs[uid]]['links'].get(attr))]
        for a, b in l_links:
            if b is None or a in d_pairs or b in l_used:
                continue
            d_pairs[a] = b
            l_used.add(b)
            l_queue.append(a)

    def tagKeys(d_snap, l_skip):
        d_keys = {}
        for uid in d_snap['order']:
            d_tags = d_snap['nodes'][uid]['tags']
            if uid not in l_skip and d_tags.get('handleTag'):
                d_keys.setdefault((d_tags['handleTag'], d_tags.get('cgmType')), []).append(uid)
        return dict([(k, l[0]) for k, l in d_keys.items() if len(l) == 1])

    d_keysB = tagKeys(d_b, l_used)
    for key, a in tagKeys(d_a, d_pairs).items():
        if key in d_keysB:
            d_pairs[a] = d_keysB[key]
            l_used.add(d_keysB[key])

    d_unwiredB = dict([(d_b['nodes'][u]['unwiredKey'], u) for u in d_b['unwired']])
    for a in d_a['unwired']:
        uidParent, kind, idx = d_a['nodes'][a]['unwiredKey']
        b = d_unwiredB.get((d_pairs.get(uidParent), kind, idx))
        if b and b not in l_used:
            d_pairs[a] = b
            l_used.add(b)
    return d_pairs, l_used


class Findings(object):
    """Differences found on one path. cat: LOST, RESPACED, DRIFT, MISSING, EXTRA, WIRING, ATTR, EXPECTED."""
    def __init__(self):
        self.l_items = []

    def add(self, cat, role, what, a=None, b=None, size=None, edited=False, reverted=False, small=False):
        self.l_items.append({'cat': cat, 'role': role, 'what': what, 'a': a, 'b': b, 'size': size,
                             'edited': edited, 'reverted': reverted, 'small': small})

    def get(self, cat):
        return [d for d in self.l_items if d['cat'] == cat]


def _values_differ(a, b):
    if isinstance(a, float) or isinstance(b, float):
        try:
            return abs(a - b) > _TOL_ATTR * max(1.0, abs(a))
        except TypeError:
            return True
    return a != b


def compare_snapshots(d_a, d_b, d_pre=None, d_edits=None, l_expected=(), l_derived=(), mirror=False):
    """
    :parameters
        d_a, d_b | source and result snapshots
        d_pre | {uuid of source: record before any edit}, to label values that went back to the default
        d_edits | {uuid of source: edit}, to label values this tool set
        l_expected | regex list of attr names that are meant to differ on this path
        mirror | compare world positions flipped in x instead of channels

    :returns
        Findings
    """
    d_pre = d_pre or {}
    d_edits = d_edits or {}
    found = Findings()
    tolPos = max(.001, d_a['size'] * .0001)
    d_tol = {'t': tolPos, 'r': _TOL_ROT, 's': _TOL_SCALE}
    d_small = {'t': d_a['size'] * .003, 'r': .5, 's': .005}  # ...the size loaders that converge in a few loops can leave
    d_pairs, l_used = snapshots_pair(d_a, d_b)

    for uid in d_a['order'] + d_a['unwired']:
        A = d_a['nodes'][uid]
        role = A['role']
        # Judged by when the node was first seen: form handles can be set to template display by prerig
        authored = (bool(A['geo']) and A['transform'] and not _is_builtSurface(A) and not role_isDerived(role, l_derived)
                    and (uid == d_a['root'] or (d_pre.get(uid) or A)['pickable']))
        if uid not in d_pairs:
            found.add('MISSING', role, 'authored handle' if authored and _has_freeChannel(A) else 'node', A['type'],
                      edited=uid in d_edits)
            continue
        B = d_b['nodes'][d_pairs[uid]]
        PRE = d_pre.get(uid)
        d_set = d_edits.get(uid, {}).get('set', {})

        if A['transform'] and B['transform']:
            if mirror:
                _compare_mirrored(found, A, B, authored, uid in d_edits, d_tol, d_small)
            else:
                _compare_channels(found, A, B, PRE, d_set, authored, d_tol, d_small)
            if not mirror and A['rotateOrder'] != B['rotateOrder']:
                found.add('LOST' if authored else 'DRIFT', role, 'rotateOrder', A['rotateOrder'], B['rotateOrder'])

        _compare_geo(found, A, B, PRE, authored, uid in d_edits and bool(d_edits[uid]['cv']), d_tol, d_small, mirror)
        _compare_user(found, A, B, PRE, d_set, l_expected, authored, uid == d_a['root'], mirror)

        # ...wiring
        for attr in sorted(set(A['links']) | set(B['links']), key=_natural):
            a, b = A['links'].get(attr), B['links'].get(attr)
            if a is None or b is None or d_pairs.get(a) != b:
                found.add('WIRING', role, attr, d_a['nodes'][a]['role'] if a else None,
                          d_b['nodes'][b]['role'] if b else None)
        for attr in sorted(set(A['outside']) ^ set(B['outside'])):
            found.add('EXPECTED' if _matches(attr, l_expected) else 'WIRING', role, attr + ' (outside)',
                      A['outside'].get(attr), B['outside'].get(attr))

    for uid in d_b['order'] + d_b['unwired']:
        if uid not in l_used:
            found.add('EXTRA', d_b['nodes'][uid]['role'], 'node', None, d_b['nodes'][uid]['type'])
    return found


def _matches(attr, l_patterns):
    return any([re.match(p + '$', attr) for p in l_patterns])


def _compare_channels(found, A, B, PRE, d_set, authored, d_tol, d_small):
    d_rel = _matrix_diff(A['relative'], B['relative'])
    for group in ('t', 'r', 's'):
        d_byState = {'free': [], 'other': []}
        for attr in _d_groups[group]:
            chA, chB = A['channels'][attr], B['channels'][attr]
            if abs(chA['value'] - chB['value']) > d_tol[group]:
                d_byState['free' if chA['state'] == 'free' else 'other'].append(attr)
            if chA['state'] != chB['state'] and 'free' in (chA['state'], chB['state']):
                found.add('WIRING', A['role'], attr + ' state', chA['state'], chB['state'])

        moved = d_rel[group] > d_tol[group]
        small = d_rel[group] < d_small[group]
        for state, l_attrs in d_byState.items():
            if not l_attrs:
                continue
            l_a = [A['channels'][a]['value'] for a in l_attrs]
            l_b = [B['channels'][a]['value'] for a in l_attrs]
            what = ' '.join(l_attrs)
            edited = any([a in d_set for a in l_attrs])
            reverted = bool(PRE) and all([abs(PRE['channels'][a]['value'] - v) <= d_tol[group]
                                          for a, v in zip(l_attrs, l_b)])
            if state == 'other' or not authored:
                cat = 'DRIFT'
            else:
                cat = 'LOST' if moved else 'RESPACED'
            found.add(cat, A['role'], what, l_a, l_b, d_rel[group], edited, reverted, small)
        if moved and not d_byState['free'] and not d_byState['other']:
            found.add('DRIFT', A['role'], group + ' followed its parent', size=d_rel[group], small=small)


def _compare_mirrored(found, A, B, authored, edited, d_tol, d_small):
    """Handles should land at the flipped position. Orientation is not judged: each block type flips axes its own way."""
    posA, posB = A['world'][12:15], B['world'][12:15]
    size = _dist((-posA[0], posA[1], posA[2]), posB)
    if size <= d_tol['t']:
        return
    free = any([A['channels'][a]['state'] == 'free' for a in _d_groups['t']])
    found.add('LOST' if authored and free else 'DRIFT', A['role'], 'mirrored position',
              [-posA[0], posA[1], posA[2]], posB, size, edited, small=size < d_small['t'])


def _compare_geo(found, A, B, PRE, authored, edited, d_tol, d_small, mirror):
    if len(A['geo']) != len(B['geo']):
        found.add('LOST' if authored else 'DRIFT', A['role'], 'shape count', len(A['geo']), len(B['geo']))
        return
    for i, (gA, gB) in enumerate(zip(A['geo'], B['geo'])):
        what = '{0}[{1}]'.format(gA['type'], i)
        if gA['type'] != gB['type']:
            found.add('LOST' if authored else 'DRIFT', A['role'], what + ' type', gA['type'], gB['type'])
            continue
        if gA['count'] != gB['count']:
            found.add('LOST' if authored and gA['authored'] else 'DRIFT', A['role'], what + ' point count',
                      gA['count'], gB['count'], edited=edited)
            continue
        if gA['authored'] != gB['authored']:
            found.add('LOST' if authored else 'DRIFT', A['role'], what + ' history', 'none' if gA['authored'] else 'built',
                      'none' if gB['authored'] else 'built', edited=edited)
            continue
        if mirror or not gA['points'] or not gB['points']:
            continue

        def sized(l_points):
            """Both sides through the source matrix, so only the shape differs and the size is in scene units."""
            return _points_move(l_points, A['relative']) if A['relative'] else l_points

        l_diff = [_dist(p, q) for p, q in zip(sized(gA['points']), sized(gB['points']))]
        size = max(l_diff)
        if size <= d_tol['t']:
            continue
        reverted = False
        if PRE and i < len(PRE['geo']) and PRE['geo'][i]['points'] and len(PRE['geo'][i]['points']) == len(gB['points']):
            reverted = max([_dist(p, q) for p, q in zip(sized(PRE['geo'][i]['points']), sized(gB['points']))]) <= d_tol['t']
        cat = 'LOST' if authored else 'DRIFT'
        if A['transform'] and B['transform']:
            l_relA = _points_move(gA['points'], A['relative'])
            l_relB = _points_move(gB['points'], B['relative'])
            if max([_dist(p, q) for p, q in zip(l_relA, l_relB)]) <= d_tol['t']:
                cat = 'RESPACED'
        found.add(cat, A['role'], '{0} {1} of {2} points'.format(what, len([d for d in l_diff if d > d_tol['t']]),
                                                                 len(l_diff)),
                  size=size, edited=edited, reverted=reverted, small=size < d_small['t'])


def _is_flipped(a, b):
    """A mirror swaps shape names such as widePos and wideNeg on purpose."""
    if not (isinstance(a, str) and isinstance(b, str)):
        return False
    return (a[-3:], b[-3:]) in (('Pos', 'Neg'), ('Neg', 'Pos')) and a[:-3] == b[:-3]


def _compare_user(found, A, B, PRE, d_set, l_expected, authored, isBlock, mirror):
    for attr in sorted(set(A['user']) | set(B['user']), key=_natural):
        dA, dB = A['user'].get(attr), B['user'].get(attr)
        if dA and dB and not _values_differ(dA['value'], dB['value']):
            continue
        a = dA['value'] if dA else '<no attr>'
        b = dB['value'] if dB else '<no attr>'
        dPre = PRE['user'].get(attr) if PRE else None
        reverted = bool(dPre and dB) and not _values_differ(dPre['value'], dB['value'])
        size = None
        if dA and dB and isinstance(a, (int, float)) and isinstance(b, (int, float)):
            size = abs(a - b)
        if _matches(attr, l_expected) or (mirror and _is_flipped(a, b)):
            cat = 'EXPECTED'
        elif not dA or dA['state'] != 'free':
            cat = 'DRIFT'
        elif isBlock:
            cat = 'ATTR'
        elif authored and dA['keyable']:
            cat = 'LOST'
        else:
            cat = 'DRIFT'
        found.add(cat, A['role'], attr, a, b, size, attr in d_set, reverted)


# DIALOGS ====================================================================
class DialogGuard(object):
    """
    Swap the Maya dialogs that block code opens, so nothing waits on a click. Restored on exit, also after an error.

    The first name prompt after name_set gets that name and OK. Every other dialog gets its cancel answer. All are logged.
    """
    _l_names = ('promptDialog', 'confirmDialog', 'fileDialog2', 'layoutDialog')

    def __init__(self):
        self.d_original = {}
        self.l_calls = []
        self.name = None
        self.lastText = ''

    def name_set(self, name):
        self.name = name

    def calls_pop(self):
        l_calls, self.l_calls = self.l_calls, []
        self.name = None
        return l_calls

    def __enter__(self):
        for name in self._l_names:
            self.d_original[name] = getattr(mc, name)
        mc.promptDialog = self.promptDialog
        mc.confirmDialog = self.confirmDialog
        mc.fileDialog2 = self.fileDialog2
        mc.layoutDialog = self.layoutDialog
        return self

    def __exit__(self, *args):
        for name, func in self.d_original.items():
            setattr(mc, name, func)
        return False

    def _log(self, kind, kws, answer):
        text = '{0} "{1}" answered {2}'.format(kind, kws.get('title', kws.get('t', '')), answer)
        self.l_calls.append(text)
        log.info(text)

    def promptDialog(self, *args, **kws):
        if kws.get('query') or kws.get('q'):
            return self.lastText
        if self.name is not None:
            self.lastText, self.name = self.name, None
            self._log('promptDialog', kws, 'OK, name ' + self.lastText)
            return 'OK'
        self.lastText = ''
        self._log('UNEXPECTED promptDialog', kws, 'Cancel')
        return kws.get('cancelButton', 'Cancel')

    def confirmDialog(self, *args, **kws):
        answer = kws.get('cancelButton', kws.get('dismissString', 'Cancel'))
        self._log('UNEXPECTED confirmDialog', kws, answer)
        return answer

    def fileDialog2(self, *args, **kws):
        self._log('UNEXPECTED fileDialog2', kws, None)
        return None

    def layoutDialog(self, *args, **kws):
        self._log('UNEXPECTED layoutDialog', kws, 'dismiss')
        return 'dismiss'


# PROGRESS ===================================================================
class Cancelled(Exception):
    pass


class Progress(object):
    """Main progress bar. Block code starts and ends the same bar, so every step starts it again at the right place."""
    def __init__(self, stepMax):
        self.stepMax = stepMax
        self.i = 0
        self.bar = None

    def step(self, status, advance=1):
        """Raises Cancelled when Esc was pressed. Only checked between steps, so a long path finishes first."""
        if self.bar and mc.progressBar(self.bar, q=True, isCancelled=True):
            raise Cancelled()
        self.end()
        self.bar = cgmUI.doStartMayaProgressBar(self.stepMax, 'blockDat round trip | ' + status, interruptableState=True)
        if self.bar:
            mc.progressBar(self.bar, edit=True, progress=self.i)
            mc.refresh()
        self.i += advance

    def end(self):
        if self.bar:
            cgmUI.doEndMayaProgressBar(self.bar)
            self.bar = None


# SCENE ======================================================================
def _scene_new():
    mc.file(new=True, force=True)
    r9Meta.resetCache()  # ...nodes keep their UUID through a reopen, so a stale cache would hand back dead meta


def _scene_open(path):
    try:
        mc.file(path, open=True, force=True, ignoreVersion=True)
    finally:
        r9Meta.resetCache()


def _scene_save(path):
    mc.file(rename=path)
    mc.file(save=True, force=True, type='mayaAscii')


# BUILD ======================================================================
def _attrs_set(mBlock, d_attrs):
    for attr, value in d_attrs.items():
        if not mc.attributeQuery(attr, node=mBlock.mNode, exists=True):
            raise ValueError('case sets an attr this block does not have: {0}'.format(attr))
        ATTR.set(mBlock.mNode, attr, value)


def _lists_set(mBlock, d_lists):
    for attr, l_values in d_lists.items():
        if attr == 'loftList':
            ATTR.datList_connect(mBlock.mNode, attr, l_values, mode='enum',
                                 enum=BLOCKSHARE._d_attrsTo_make['loftShape'])
        else:
            ATTR.datList_connect(mBlock.mNode, attr, l_values,
                                 mode='string' if isinstance(l_values[0], str) else 'int')


def _state_change(mBlock, state, **kws):
    """changeState returns False when it fails without raising."""
    if not mBlock.changeState(state, **kws) or mBlock.getState(True) != state:
        raise RuntimeError('changeState to {0} did not get there. State is {1}'.format(state, mBlock.getState(True)))


def _geo_add(mBlock, d_geo, size):
    """Add an artist mesh with the block module's own function. It works on a copy, so the mesh made here is deleted."""
    def cube(name, side):
        return mc.polyCube(name=name, width=side, height=side * .8, depth=side * .6, constructionHistory=False)[0]

    before = len(mBlock.msgList_get(d_geo['msgList']) or [])
    mMesh = cgmMeta.asMeta(cube('rtGeo', size * .2))
    if d_geo.get('nested'):
        mChild = cgmMeta.asMeta(cube('rtGeoChild', size * .1))
        mChild.p_parent = mMesh
        mChild.ty = size * .2
    getattr(mBlock.p_blockModule, d_geo['func'])(mBlock, *(list(d_geo.get('args', [])) + [[mMesh.mNode]]))
    mMesh.delete()
    if len(mBlock.msgList_get(d_geo['msgList']) or []) <= before:
        raise RuntimeError('{0} added nothing to {1}'.format(d_geo['func'], d_geo['msgList']))


def case_build(d_case, folder, progress, edits=True):
    """
    Build the source block and save it.

    :returns
        dict - scene(path), uuid, source(snapshot), pre{uuid: record}, edits{uuid: edit}
    """
    d_type = _d_types[d_case['type']]
    _scene_new()
    mc.select(clear=True)
    d_kws = {'blockType': d_case['type'], 'autoForm': False, 'name': 'rtSource'}
    if d_type['side']:
        d_kws['side'] = d_type['side']
    if d_case.get('profile'):
        d_kws['blockProfile'] = d_case['profile']
    if d_case.get('baseSize'):
        d_kws['baseSize'] = d_case['baseSize']
    mBlock = cgmMeta.createMetaNode('cgmRigBlock', **d_kws)

    _attrs_set(mBlock, d_case.get('attrs', {}))
    _lists_set(mBlock, d_case.get('lists', {}))
    _state_change(mBlock, 'define', forceNew=True)

    if d_type['side'] in ('left', 'right'):
        # Off the center line, so a mirror has something to flip
        mBlock.tx = _blockSize_get(mBlock.mNode) * (1 if d_type['side'] == 'left' else -1)

    d_pre, d_edits, l_done = {}, {}, []
    l_derived = d_type.get('derived', [])
    for state in _l_states[:_l_states.index(d_case.get('stop', 'prerig')) + 1]:
        progress.step('{0} | build {1}'.format(d_case['id'], state), advance=0)
        if state != 'define':
            _state_change(mBlock, state)
        if state == 'form':
            for d_geo in d_case.get('geo', []):
                _geo_add(mBlock, d_geo, _blockSize_get(mBlock.mNode))
        d_snap = snapshot_get(mBlock)
        for uid, d_node in d_snap['nodes'].items():
            d_pre.setdefault(uid, d_node)
        if edits:
            d_edits.update(edits_make(mBlock, d_snap, l_done, l_derived, editBlock=state == 'define'))

    # Last, because define and form raise small values
    if edits:
        d_late = dict([(a, v) for a, v in d_type.get('lateAttrs', {}).items()
                       if mc.attributeQuery(a, node=mBlock.mNode, exists=True)])
        _attrs_set(mBlock, d_late)
        if d_late:
            d_edits.setdefault(_uuid(mBlock.mNode), {'role': 'block', 'set': {}, 'cv': None, 'stuck': []})['set'].update(d_late)

    d_source = snapshot_get(mBlock)
    scene = os.path.join(folder, re.sub(r'\W+', '_', d_case['id']) + '.ma').replace('\\', '/')
    _scene_save(scene)
    return {'scene': scene, 'uuid': d_source['root'], 'source': d_source, 'pre': d_pre, 'edits': d_edits}


# PATHS ======================================================================
# Each takes the source block and returns the block to compare with it. The scene was just reopened.
def path_reopen(mBlock, guard, folder):
    return mBlock


def path_dupSame(mBlock, guard, folder):
    guard.name_set(mBlock.cgmName)
    return BLOCKUTILS.duplicate(mBlock)


def path_dupNew(mBlock, guard, folder):
    guard.name_set('rtRenamed')
    return BLOCKUTILS.duplicate(mBlock)


def path_scene(mBlock, guard, folder):
    mBlock.saveBlockDat()
    _state_change(mBlock, 'define')
    _state_change(mBlock, 'define', forceNew=True)
    mBlock.loadBlockDat()
    return mBlock


def path_file(mBlock, guard, folder):
    mDat = MRSDAT.BlockDat(mBlock)
    mDat.dir_export = folder
    mDat.write()  # ...returns None even when it fails, so look for the file
    l_files = [f for f in os.listdir(folder) if f.endswith('.cgmBlockDat')]
    if len(l_files) != 1:
        raise RuntimeError('write left {0} .cgmBlockDat files in {1}, expected 1'.format(len(l_files), folder))
    mNew = MRSDAT.BlockDat(filepath=os.path.join(folder, l_files[0]).replace('\\', '/'))
    guard.name_set(mBlock.cgmName)
    return mNew.create()


def path_rebuild(mBlock, guard, folder):
    return BLOCKUTILS.rebuild(mBlock)


def path_mirror(mBlock, guard, folder):
    return BLOCKUTILS.blockMirror_create(mBlock)


# expected = attr names meant to differ. newBlock = the source is still there afterwards and should not have changed
_l_nameAttrs = ('cgmName', r'nameList_\d+')
_d_paths = {'reopen': {'func': path_reopen, 'expected': ()},
            'dupSame': {'func': path_dupSame, 'expected': (), 'newBlock': True},
            'dupNew': {'func': path_dupNew, 'expected': _l_nameAttrs, 'newBlock': True},
            'scene': {'func': path_scene, 'expected': ()},
            'file': {'func': path_file, 'expected': (), 'newBlock': True},
            'rebuild': {'func': path_rebuild, 'expected': ()},
            'mirror': {'func': path_mirror, 'newBlock': True, 'mirror': True,
                       'expected': _l_nameAttrs + ('side', 'cgmDirection', 'blockMirror')}}
_l_paths = ['reopen', 'dupSame', 'dupNew', 'scene', 'file', 'mirror']  # ...rebuild only when asked for
_l_pathsQuick = ['reopen', 'dupNew', 'scene', 'file']


def path_run(name, d_case, d_built, folder, guard):
    """Reopen the source, run one path, compare. Never raises: a failure is part of the result."""
    d_path = _d_paths[name]
    d_result = {'case': d_case['id'], 'path': name, 'status': 'ok', 'seconds': 0, 'found': None, 'disturbed': None,
                'error': '', 'notes': [], 'dialogs': [], 'unwired': []}
    if name == 'mirror' and _d_types[d_case['type']]['side'] not in ('left', 'right'):
        d_result.update(status='skipped', error='not sided')
        return d_result

    d_source = d_built['source']
    d_kws = {'d_pre': d_built['pre'], 'd_edits': d_built['edits'], 'l_derived': _d_types[d_case['type']].get('derived', [])}
    pathFolder = tempfile.mkdtemp(prefix=name + '_', dir=folder)
    guard.calls_pop()
    try:
        _scene_open(d_built['scene'])
        mSource = cgmMeta.asMeta(mc.ls(d_built['uuid'], long=True)[0])
        mc.select(clear=True)
        _t = time.time()
        mResult = d_path['func'](mSource, guard, pathFolder)
        d_result['seconds'] = time.time() - _t
        if not mResult:
            raise RuntimeError('path returned {0}, not a block'.format(mResult))

        d_after = snapshot_get(mResult)
        if d_after['state'] != d_source['state']:
            d_result['notes'].append('result stopped at state {0}, source is at {1}'.format(d_after['state'],
                                                                                           d_source['state']))
        d_result['found'] = compare_snapshots(d_source, d_after, l_expected=d_path['expected'],
                                              mirror=d_path.get('mirror', False), **d_kws)
        d_result['unwired'] = [d_after['nodes'][u]['role'] for u in d_after['unwired']]
        if d_path.get('newBlock'):
            if d_after['root'] == d_built['uuid']:
                raise RuntimeError('path handed back the source block, not a new one')
            d_result['disturbed'] = compare_snapshots(d_source, snapshot_get(mSource), l_expected=('blockMirror',), **d_kws)
    except Exception as err:
        d_result.update(status='FAILED', error='{0}: {1}'.format(type(err).__name__, err))
        d_result['traceback'] = traceback.format_exc()
    d_result['dialogs'] = guard.calls_pop()
    return d_result


# REPORT =====================================================================
_l_cats = ['LOST', 'ATTR', 'MISSING', 'EXTRA', 'WIRING', 'RESPACED', 'DRIFT', 'EXPECTED']


def _short(value):
    if isinstance(value, float):
        return '{0:.4g}'.format(value)
    if isinstance(value, (list, tuple)):
        return '(' + ', '.join([_short(v) for v in value]) + ')'
    text = str(value)
    return text if len(text) < 60 else text[:57] + '...'


def _finding_line(d):
    l_flags = [f for f in ('edited', 'reverted', 'small') if d[f]]
    text = '{0} | {1} | {2}'.format(d['cat'], d['role'], d['what'])
    if d['a'] is not None or d['b'] is not None:
        text += ' | {0} -> {1}'.format(_short(d['a']), _short(d['b']))
    if d['size'] is not None:
        text += ' | off by {0}'.format(_short(d['size']))
    if l_flags:
        text += ' | ' + ', '.join(l_flags).replace('reverted', 'REVERTED TO DEFAULT')
    return text


def _summary_line(d_result):
    head = '{0} | {1} | {2:.1f}s'.format(d_result['case'], d_result['path'], d_result['seconds'])
    if d_result['status'] != 'ok':
        return '{0} | {1} | {2}'.format(head, d_result['status'], d_result['error'])
    found = d_result['found']
    l_lost = found.get('LOST')
    text = '{0} | LOST {1}'.format(head, len(l_lost))
    if l_lost:
        text += ' ({0} edited, {1} to default, {2} small)'.format(*[len([d for d in l_lost if d[k]])
                                                                    for k in ('edited', 'reverted', 'small')])
    for cat in _l_cats[1:-1]:
        text += ' | {0} {1}'.format(cat.lower(), len(found.get(cat)))
    l_drift = [d['size'] for d in found.get('DRIFT') if d['size']]
    if l_drift:
        text += ' (max {0})'.format(_short(max(l_drift)))
    if d_result['disturbed'] is not None:
        l_disturbed = [d for d in d_result['disturbed'].l_items if d['cat'] != 'EXPECTED']
        text += ' | SOURCE DISTURBED {0}'.format(len(l_disturbed)) if l_disturbed else ' | source untouched'
    l_unexpected = [t for t in d_result['dialogs'] if t.startswith('UNEXPECTED')]
    if l_unexpected:
        text += ' | dialogs {0}'.format(len(l_unexpected))
    if d_result['path'] == 'mirror':
        text += ' | positions, counts and attrs only: rotate, scale and CVs are not judged'
    for note in d_result['notes']:
        text += ' | NOTE ' + note
    return text


def _detail_lines(d_result):
    l_lines = ['', '=== ' + _summary_line(d_result)]
    l_lines += ['  dialog: ' + t for t in d_result['dialogs']]
    if d_result.get('traceback'):
        l_lines += ['  ' + t for t in d_result['traceback'].splitlines()]
    if d_result['found']:
        for cat in _l_cats:
            l_found = sorted(d_result['found'].get(cat), key=lambda d: -(d['size'] or 0))
            l_lines += ['  ' + _finding_line(d) for d in l_found]
        l_lines += ['  unwired in result: ' + r for r in d_result['unwired']]
    if d_result['disturbed']:
        l_lines += ['  source after | ' + _finding_line(d) for d in d_result['disturbed'].l_items]
    return l_lines


def _build_lines(d_case, d_built, seconds):
    """What was recorded and edited on the source. Goes to the detail file."""
    d_source = d_built['source']
    l_derived = _d_types[d_case['type']].get('derived', [])
    l_lines = ['', '=== {0} | built in {1:.1f}s | {2} linked nodes, {3} unwired, {4} edited'.format(
        d_case['id'], seconds, len(d_source['order']), len(d_source['unwired']), len(d_built['edits']))]
    l_lines += ['  unwired: ' + d_source['nodes'][u]['role'] for u in d_source['unwired']]
    for uid in d_source['order']:
        d_node = d_source['nodes'][uid]
        if d_node['transform'] and d_node['geo'] and _has_freeChannel(d_node) and not _is_builtSurface(d_node) \
                and d_node['role'] not in d_source['controls']:
            l_lines.append('  free handle controls_get does not return: ' + d_node['role'])
        # ...a handle that was never edited cannot show a loss, so say which ones those are
        if d_node['transform'] and d_node['geo'] and uid != d_source['root'] and uid not in d_built['edits'] \
                and not _is_builtSurface(d_node):
            _reason = 'derived' if role_isDerived(d_node['role'], l_derived) else \
                'no free channel' if not _has_freeChannel(d_node) else 'not pickable'
            l_lines.append('  not edited, {0}: {1}'.format(_reason, d_node['role']))
    for uid, d_edit in d_built['edits'].items():
        l_lines.append('  edit | {0} | {1}{2}'.format(d_edit['role'], ' '.join(sorted(d_edit['set'])),
                                                      ' cv[{0}]'.format(d_edit['cv'][1]) if d_edit['cv'] else ''))
        if d_edit['stuck']:
            l_lines.append('  edit did not stick | {0} | {1}'.format(d_edit['role'], ' '.join(d_edit['stuck'])))
        d_node = d_source['nodes'].get(uid)
        if not d_node:
            l_lines.append('  edited handle was gone by the end of the build | ' + d_edit['role'])
            continue
        l_over = []
        for attr, value in d_edit['set'].items():
            d_now = d_node['channels'].get(attr) or d_node['user'].get(attr)
            if d_now and attr not in d_edit['stuck'] and abs(d_now['value'] - value) > .001:
                l_over.append(attr)
        if l_over:
            l_lines.append('  edit replaced by a later state | {0} | {1}'.format(d_edit['role'], ' '.join(l_over)))
    return l_lines


def _lost_table(l_results):
    """What was lost per role with the indices folded, over every case: one line each."""
    d_rows = {}
    for d_result in l_results:
        if d_result['status'] != 'ok' or d_result['path'] == 'reopen':
            continue
        for d in d_result['found'].l_items:
            # ...an authored handle the build drives by now can still end up elsewhere, and the offset held an artist's edit
            if d['small'] or not (d['cat'] in ('LOST', 'ATTR', 'MISSING') or (d['cat'] == 'DRIFT' and d['edited'])):
                continue
            role = re.sub(r'\d+', '#', d['role'])
            what = re.sub(r'\d+', '#', d['what'])
            what = {'t': 'translate', 'r': 'rotate', 's': 'scale'}[what[0]] if re.match(r'[trs][xyz]( |$)', what) else what
            what = re.sub(r'# of # points', 'cvs', what)
            blockType = d_result['case'].split('.')[0]
            d_row = d_rows.setdefault((blockType, d['cat'], role, what), {'paths': {}, 'max': 0, 'reverted': 0, 'count': 0})
            d_row['paths'][d_result['path']] = d_row['paths'].get(d_result['path'], 0) + 1
            d_row['max'] = max(d_row['max'], d['size'] or 0)
            d_row['count'] += 1
            d_row['reverted'] += 1 if d['reverted'] else 0
    l_lines = []
    for key, d_row in sorted(d_rows.items(), key=lambda kv: (kv[0][0], kv[0][1], -kv[1]['count'], kv[0][2])):
        l_lines.append('{0} | max {1} | {2} of {3} to default | {4}'.format(
            ' | '.join(key), _short(float(d_row['max'])), d_row['reverted'], d_row['count'],
            ' '.join(['{0}:{1}'.format(p, d_row['paths'][p]) for p in _d_paths if p in d_row['paths']])))
    return l_lines


# RUN ========================================================================
def _as_list(value):
    return [value] if isinstance(value, str) else list(value)


def cases_get(blockTypes=None, cases=None):
    """Cases from the table by block type ('all' for every one) or case id. Neither gives the quick case."""
    if cases:
        l_ids = _as_list(cases)
        l_unknown = [i for i in l_ids if i not in [d['id'] for d in _l_cases]]
        if l_unknown:
            raise ValueError('No case {0}. Cases: {1}'.format(l_unknown, [d['id'] for d in _l_cases]))
        return [d for d in _l_cases if d['id'] in l_ids]
    if blockTypes:
        l_types = _as_list(blockTypes)
        if 'all' in l_types:
            return list(_l_cases)
        l_unknown = [t for t in l_types if t not in _d_types]
        if l_unknown:
            raise ValueError('No cases for block type {0}. Types: {1}'.format(l_unknown, sorted(_d_types)))
        return [d for d in _l_cases if d['type'] in l_types]
    return [d for d in _l_cases if d['id'] == _quickCase]


def run(blockTypes=None, cases=None, paths=None, edits=True, discardUnsaved=False, keepFiles=False):
    """
    :parameters
        blockTypes | str or list, 'all' for every type
        cases | str or list of case ids. Wins over blockTypes
        paths | str or list from _d_paths. Default is every path but rebuild, or the short list for the quick run
        edits | False leaves the block as built, to see what a clean block loses
        discardUnsaved | allow the run to throw away unsaved changes in the open scene
        keepFiles | keep the temp scenes and blockDat files. The detail report is always kept

    :returns
        list of result dicts, or False when it refused to run
    """
    print('blockDat_roundTrip v{0} | {1}'.format(__version__, __file__))

    if mc.file(q=True, modified=True) and not discardUnsaved:
        print('REFUSED: the open scene has unsaved changes and this run opens new scenes. '
              'Save it, or pass discardUnsaved=True to lose those changes. Nothing was touched.')
        return False

    quick = not blockTypes and not cases
    l_cases = cases_get(blockTypes, cases)
    l_paths = _as_list(paths) if paths else (_l_pathsQuick if quick else _l_paths)
    l_unknown = [p for p in l_paths if p not in _d_paths]
    if l_unknown:
        raise ValueError('No path {0}. Paths: {1}'.format(l_unknown, list(_d_paths)))

    for blockType in sorted(set([d['type'] for d in l_cases])):
        for text in _d_types[blockType].get('leftOut', []):
            print('left out | {0} | {1}'.format(blockType, text))

    sceneBefore = mc.file(q=True, sceneName=True)
    folder = tempfile.mkdtemp(prefix='cgmBlockDatRoundTrip_').replace('\\', '/')
    detail = folder + '/detail.txt'
    progress = Progress(len(l_cases) * (len(l_paths) + 1))
    l_results, l_buildFails, cancelled = [], [], False
    _t_start = time.time()

    def report(l_lines):
        with open(detail, 'a', encoding='utf-8') as f:
            f.write('\n'.join(l_lines) + '\n')

    report(['blockDat_roundTrip v{0} | edits {1} | paths {2}'.format(__version__, edits, ' '.join(l_paths))])
    try:
        with DialogGuard() as guard:
            for d_case in l_cases:
                caseFolder = tempfile.mkdtemp(prefix='case_', dir=folder)
                _t = time.time()
                try:
                    progress.step('{0} | build'.format(d_case['id']))
                    guard.calls_pop()
                    d_built = case_build(d_case, caseFolder, progress, edits)
                except Cancelled:
                    raise
                except Exception as err:
                    text = '{0} | BUILD FAILED | {1}: {2}'.format(d_case['id'], type(err).__name__, err)
                    l_buildFails.append(text)
                    print(text)
                    report(['', '=== ' + text] + ['  dialog: ' + t for t in guard.calls_pop()]
                           + ['  ' + t for t in traceback.format_exc().splitlines()])
                    continue
                l_buildDialogs = guard.calls_pop()
                report(_build_lines(d_case, d_built, time.time() - _t) + ['  build dialog: ' + t for t in l_buildDialogs])

                for name in l_paths:
                    progress.step('{0} | {1}'.format(d_case['id'], name))
                    d_result = path_run(name, d_case, d_built, caseFolder, guard)
                    l_results.append(d_result)
                    report(_detail_lines(d_result))
                if not keepFiles:
                    _scene_new()
                    shutil.rmtree(caseFolder, ignore_errors=True)
    except Cancelled:
        cancelled = True
    finally:
        progress.end()
        _scene_new()
        if sceneBefore and os.path.exists(sceneBefore):
            try:
                _scene_open(sceneBefore)
            except Exception as err:
                print('Reopening {0} reported an error, check it loaded: {1}'.format(sceneBefore, err))

    l_lines = ['', '--- blockDat_roundTrip v{0} summary | {1} cases | {2:.0f}s{3} ---'.format(
        __version__, len(l_cases), time.time() - _t_start, ' | CANCELLED, finished paths only' if cancelled else '')]
    l_lines += l_buildFails + [_summary_line(d) for d in l_results]
    l_noise = [d for d in l_results if d['path'] == 'reopen' and d['found']
               and [i for i in d['found'].l_items if i['cat'] != 'EXPECTED']]
    if l_noise:
        l_lines.append('WARNING: reopen alone shows differences in {0}. That is validator noise: read the other paths '
                       'against it.'.format(', '.join([d['case'] for d in l_noise])))
    l_table = _lost_table(l_results)
    if l_table:
        l_lines += ['', 'Lost, by role (type | kind | role | what | largest | reverted | path:count). Small ones left out:']
        l_lines += l_table[:_summaryRows]
        if len(l_table) > _summaryRows:
            l_lines.append('... {0} more rows in the detail file'.format(len(l_table) - _summaryRows))
    l_lines += ['', 'Detail: ' + detail]
    print('\n'.join(l_lines))
    report(l_lines[:-1] + (['', 'Every row:'] + l_table if len(l_table) > _summaryRows else []))
    return l_results


_summaryRows = 60


# CASE TABLE =================================================================
# The only block type specific data. Rows follow Plans/Plan_BlockDatInventory_Types.md in cgmToolsDev.
#   type: side = side to build on, None when the type has no side attr. Mirror runs for left and right | derived = regexes of roles the build owns, never edited |
#         lateAttrs = block attrs set after prerig | leftOut = settings with no case, printed at the start
#   case: attrs and lists are set before define. stop = last state to build, prerig when absent |
#         geo = meshes to add at form, each {func in the block module, msgList it fills, args, nested}
_l_derivedCommon = [r'(^|\.)vector\w*Helper', r'^defineLoftMesh', r'^shaperHandles_', r'[tT]rack(er|Curve|Surface)',
                   r'^jointRadiusVisualize', r'^(define|form)Curves_', r'^\w+(Curve|Crv)$', r'(^|\.)drivenCurve',
                   r'^\w+FormLoft$']

_d_types = {
    'limb': {'side': 'left', 'derived': _l_derivedCommon, 'lateAttrs': {'jointRadius': .05},
             'leftOut': ['ikEnd=wobble: form crashes (limb:2224)',
                         'addToe without a foot helper: prerig crashes (limb:2808)']},
    'segment': {'side': 'left', 'derived': _l_derivedCommon, 'lateAttrs': {'jointRadius': .05},
                'leftOut': ['numControls=1: prerig divides by zero (segment:1279)']},
    'handle': {'side': 'left', 'derived': _l_derivedCommon, 'lateAttrs': {'jointRadius': .05},
               'leftOut': ['snapPoint with addPivot or addCog: probably crashes, it has no form handles (from reading only)']},
    'head': {'side': 'center', 'derived': _l_derivedCommon, 'lateAttrs': {'jointRadius': .05},
             'leftOut': ['a short numSubShapers list: form crashes (block_utils:8406)']},
    'eye': {'side': 'left', 'derived': _l_derivedCommon, 'lateAttrs': {'lidJointDepth': -.02},
            'leftOut': ['full lid with an even numConLids: prerig crashes (eye:2055)']},
    'eyeMain': {'side': 'center', 'derived': _l_derivedCommon},
    'muzzle': {'side': 'center', 'derived': _l_derivedCommon,
               'leftOut': ['lipSetup=none: prerig crashes (muzzle:3789)',
                           'defineProfile muzzle or beak: define makes no handles (muzzle:1022)',
                           'noseSetup without a jaw, mouthBagSetup without lips: define crashes',
                           'cheekSetup=double: raises']},
    'brow': {'side': 'center', 'derived': _l_derivedCommon,
             'leftOut': ['browType=side: makes no define handles, so form fails']},
    'master': {'side': None, 'derived': _l_derivedCommon}}

_quickCase = 'limb.pad'
_d_bezier = {'ikSetup': 'rp', 'numRoll': 3, 'segmentType': 'bezier', 'ikSplineBezierMode': 'prerig'}

_d_bezierIk = {'ikSplineBezierMode': 'prerig'}
_d_handleGeo = {'func': 'proxyGeo_add', 'msgList': 'proxyMeshGeo'}
_l_teethGeo = [{'func': 'teethProxyGeo_add', 'args': ['Upr'], 'msgList': 'teethUprMeshProxy'},
               {'func': 'teethProxyGeo_add', 'args': ['Lwr'], 'msgList': 'teethLwrMeshProxy'}]
_l_muzzleSize = [17.6, 7.2, 8.4]
_d_mouth = {'defineProfile': 'human', 'jawLwrSetup': 'simple', 'jawUprSetup': 'simple', 'lipSetup': 'default',
            'numJointsLipUpr': 3, 'numJointsLipLwr': 3, 'numConLips': 3}
_d_muzzle = dict(_d_mouth, muzzleSetup='dag', noseSetup='simple', numJointsNoseTip=1, numJointsNostril=1,
                 chinSetup='single', cheekSetup='single', cheekUprSetup='single', smileSetup='single',
                 sneerSetup='single', tongueSetup='single', teethUprSetup='simple', teethLwrSetup='simple',
                 mouthBagSetup='define')

_l_cases = [
    # The case that showed the loss in Maya first: a renamed duplicate of a pad limb
    {'id': 'limb.pad', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp', 'ikEnd': 'pad'}},
    {'id': 'limb.default', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp'}},
    {'id': 'limb.arm', 'type': 'limb', 'profile': 'arm'},
    {'id': 'limb.plantigradeRear', 'type': 'limb', 'profile': 'leg plantigrade rear'},
    {'id': 'limb.plantigradeFront', 'type': 'limb', 'profile': 'leg plantigrade front'},
    {'id': 'limb.digitgradeFront', 'type': 'limb', 'profile': 'leg digitgrade front'},
    {'id': 'limb.ungulateFront', 'type': 'limb', 'profile': 'leg ungulate front'},
    {'id': 'limb.crab', 'type': 'limb', 'profile': 'leg crab'},
    {'id': 'limb.thumb', 'type': 'limb', 'profile': 'thumb', 'lists': {'nameList': ['a', 'b', 'c', 'd']}},
    {'id': 'limb.finger', 'type': 'limb', 'profile': 'finger', 'lists': {'nameList': ['a', 'b', 'c', 'd', 'e']}},
    {'id': 'limb.nub', 'type': 'limb', 'profile': 'nub', 'attrs': {'numControls': 2, 'numShapers': 2},
     'lists': {'nameList': ['a', 'b']}},
    {'id': 'limb.ball', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp', 'ikEnd': 'ball'}},
    {'id': 'limb.proxy', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp', 'ikEnd': 'proxy'}},
    {'id': 'limb.noSubs', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp', 'numSubShapers': 0}},
    {'id': 'limb.cog', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'rp', 'addCog': True}},
    {'id': 'limb.rolls', 'type': 'limb', 'profile': 'arm', 'attrs': {'numRoll': 3}, 'lists': {'rollCount': [3, 1, 2]}},
    {'id': 'limb.bezier5', 'type': 'limb', 'profile': 'arm', 'attrs': dict(_d_bezier, segmentMidIKControl=True),
     'lists': {'rollCount': [3, 1, 2]}},
    {'id': 'limb.bezier2', 'type': 'limb', 'profile': 'arm', 'attrs': dict(_d_bezier, segmentMidIKControl=False),
     'lists': {'rollCount': [3, 1, 2]}},
    {'id': 'limb.noIk', 'type': 'limb', 'profile': 'default', 'attrs': {'ikSetup': 'none'}},

    {'id': 'segment.simple', 'type': 'segment', 'profile': 'simple'},
    {'id': 'segment.noSubs', 'type': 'segment',
     'attrs': {'numShapers': 3, 'numSubShapers': 0, 'numControls': 3, 'numJoints': 3}},
    {'id': 'segment.spineUp', 'type': 'segment', 'profile': 'spineUp'},
    {'id': 'segment.spineSwim', 'type': 'segment', 'profile': 'spineSwim'},
    {'id': 'segment.mid0', 'type': 'segment', 'profile': 'simple', 'attrs': {'ikMidControlNum': 0}},
    {'id': 'segment.mid1', 'type': 'segment', 'profile': 'simple', 'attrs': {'ikMidControlNum': 1}},
    {'id': 'segment.mid3', 'type': 'segment', 'profile': 'simple', 'attrs': {'ikMidControlNum': 3}},
    {'id': 'segment.bezier', 'type': 'segment', 'profile': 'simple',
     'attrs': dict(_d_bezierIk, ikSetup='bezier', ikMidControlNum=1)},
    {'id': 'segment.pivotSimple', 'type': 'segment', 'profile': 'simple', 'attrs': {'addPivot': 'simple'}},
    {'id': 'segment.pivotWobbleOnly', 'type': 'segment', 'profile': 'simple', 'attrs': {'addPivot': 'wobbleOnly'}},
    {'id': 'segment.pivotWobbleAdd', 'type': 'segment', 'profile': 'simple', 'attrs': {'addPivot': 'wobbleAdd'}},
    {'id': 'segment.pivotBallRotate', 'type': 'segment', 'profile': 'simple', 'attrs': {'addPivot': 'ballRotate'}},
    {'id': 'segment.buildEndDag', 'type': 'segment', 'attrs': {'buildEnd': 'dag'}},

    {'id': 'handle.basic', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'hasJoint': True}},
    {'id': 'handle.basicNoJoint', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'hasJoint': False}},
    {'id': 'handle.snapPoint', 'type': 'handle', 'profile': 'snapPoint', 'attrs': {'hasJoint': True}},
    {'id': 'handle.snapPointNoJoint', 'type': 'handle', 'profile': 'snapPoint', 'attrs': {'hasJoint': False}},
    {'id': 'handle.formShape', 'type': 'handle', 'profile': 'formShape'},
    {'id': 'handle.shapers', 'type': 'handle', 'attrs': {'proxyShape': 'shapers', 'numShapers': 2, 'numSubShapers': 0}},
    {'id': 'handle.pivotSimple', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'addPivot': 'simple'}},
    {'id': 'handle.pivotWobbleOnly', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'addPivot': 'wobbleOnly'}},
    {'id': 'handle.pivotWobbleAdd', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'addPivot': 'wobbleAdd'}},
    {'id': 'handle.pivotBallRotate', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'addPivot': 'ballRotate'}},
    {'id': 'handle.cogScalePivot', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'addCog': True, 'addScalePivot': True}},
    {'id': 'handle.geoOnlyNested', 'type': 'handle', 'profile': 'basicShape', 'attrs': {'proxyShape': 'geoOnly'},
     'geo': [dict(_d_handleGeo, nested=True)]},
    {'id': 'handle.addedGeo', 'type': 'handle', 'profile': 'basicShape', 'geo': [_d_handleGeo]},

    {'id': 'head.box', 'type': 'head', 'profile': 'box'},
    {'id': 'head.simpleGeo', 'type': 'head', 'profile': 'simple',
     'geo': [{'func': 'headGeo_add', 'msgList': 'headMeshProxy'}]},
    {'id': 'head.neckShort', 'type': 'head', 'profile': 'neck short'},
    {'id': 'head.neckLong', 'type': 'head', 'profile': 'neck long'},
    {'id': 'head.noSubs', 'type': 'head', 'profile': 'neck short', 'attrs': {'neckShapers': 4, 'neckSubShapers': 0}},
    {'id': 'head.bezier', 'type': 'head', 'profile': 'neck short',
     'attrs': dict(_d_bezierIk, neckShapers=3, neckControls=3, ikMidControlNum=2, neckIK='bezier')},

    {'id': 'eye.simple', 'type': 'eye', 'profile': 'simpleEye'},
    {'id': 'eye.bare', 'type': 'eye', 'profile': 'simpleEye',
     'attrs': {'lidBuild': 'none', 'pupilBuild': 'none', 'irisBuild': 'none', 'ikSetup': False, 'buildEyeOrb': False,
               'addScalePivot': False}},
    {'id': 'eye.clamSimple', 'type': 'eye', 'profile': 'clamSimple'},
    {'id': 'eye.clam', 'type': 'eye', 'profile': 'clamSimple', 'attrs': {'lidBuild': 'clam'}},
    {'id': 'eye.ballLid', 'type': 'eye', 'profile': 'ballLid', 'attrs': {'addScalePivot': True, 'lidFanUpr': 'single'}},
    {'id': 'eye.ballLidUneven', 'type': 'eye', 'profile': 'ballLid',
     'attrs': {'numConLids': 1, 'numLidUprShapers': 3, 'numLidLwrShapers': 7, 'numLidUprJoints': 3, 'numLidLwrJoints': 4}},
    {'id': 'eye.nonSphereLid', 'type': 'eye', 'profile': 'nonSphereLid'},

    {'id': 'eyeMain.default', 'type': 'eyeMain', 'attrs': {'numSpacePivots': 0}},

    {'id': 'muzzle.full', 'type': 'muzzle', 'baseSize': _l_muzzleSize, 'attrs': _d_muzzle, 'geo': _l_teethGeo},
    {'id': 'muzzle.lines', 'type': 'muzzle', 'baseSize': _l_muzzleSize,
     'attrs': dict(_d_muzzle, cheekUprSetup='lineSimple', numUprCheek=3, smileSetup='lineSimple', numSmile=3)},
    {'id': 'muzzle.moreLips', 'type': 'muzzle', 'baseSize': _l_muzzleSize,
     'attrs': dict(_d_muzzle, numJointsLipUpr=4, numJointsLipLwr=4, numConLips=5)},
    {'id': 'muzzle.jawLips', 'type': 'muzzle', 'baseSize': _l_muzzleSize,
     'attrs': dict(_d_mouth, muzzleSetup='none', noseSetup='none', mouthBagSetup='none')},
    {'id': 'muzzle.muzzleJoint', 'type': 'muzzle', 'baseSize': _l_muzzleSize, 'attrs': dict(_d_muzzle, muzzleSetup='joint')},

    {'id': 'brow.full', 'type': 'brow', 'profile': 'default',
     'attrs': {'browType': 'full', 'formBrowNum': 1, 'formForeheadNum': 1, 'numBrowJoints': 3, 'controlTemple': False,
               'buildCenter': 'joint'}},
    {'id': 'brow.splitTemple', 'type': 'brow', 'profile': 'default',
     'attrs': {'browType': 'split', 'formBrowNum': 0, 'formForeheadNum': 0, 'numBrowJoints': 5, 'controlTemple': True,
               'buildCenter': 'none'}},

    {'id': 'master.motionJoint', 'type': 'master', 'attrs': {'addMotionJoint': True}},
    {'id': 'master.noMotionJoint', 'type': 'master', 'attrs': {'addMotionJoint': False}},
]
