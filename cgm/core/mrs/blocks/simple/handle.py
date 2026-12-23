"""
------------------------------------------
cgm.core.mrs.blocks.simple.handle
Author: Josh Burton
email: cgmonks.info@gmail.com

Website : https://github.com/jjburton/cgmTools/wiki
------------------------------------------

================================================================
"""
__MAYALOCAL = 'HANDLE'

# From Python =============================================================
import copy
import re
import time
import pprint

#>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
import logging
import importlib
logging.basicConfig()
log = logging.getLogger(__name__)
log.setLevel(logging.DEBUG)

# From Maya =============================================================
import maya.cmds as mc

# From Red9 =============================================================
from Red9.core import Red9_Meta as r9Meta
#r9Meta.cleanCache()#<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<< TEMP!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!


# From cgm ==============================================================
from cgm.core import cgm_Meta as cgmMeta
import cgm.core.cgm_General as cgmGEN

from cgm.core.lib import curve_Utils as CURVES
from cgm.core.lib import rigging_utils as CORERIG
import cgm.core.classes.NodeFactory as NODEFACTORY
from cgm.core.lib import snap_utils as SNAP
from cgm.core.lib import attribute_utils as ATTR
import cgm.core.lib.math_utils as MATH

import cgm.core.lib.distance_utils as DIST
import cgm.core.lib.shared_data as CORESHARE
import cgm.core.rig.create_utils as RIGCREATE
import cgm.core.rig.constraint_utils as RIGCONSTRAINT
import cgm.core.rig.shader_utils as SHADERS
import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES
#reload(BLOCKSHAPES)
import cgm.core.lib.transform_utils as TRANS
import cgm.core.cgmPy.validateArgs as VALID
import cgm.core.rig.joint_utils as JOINTS
import cgm.core.lib.list_utils as LISTS
import cgm.core.mrs.lib.shared_dat as BLOCKSHARE
import cgm.core.mrs.lib.ModuleControlFactory as MODULECONTROL
#reload(MODULECONTROL)
import cgm.core.mrs.lib.block_utils as BLOCKUTILS
import cgm.core.mrs.lib.builder_utils as BUILDERUTILS
import cgm.core.mrs.lib.rigShapes_utils as RIGSHAPES
import cgm.core.mrs.lib.post_utils as MRSPOST
import cgm.core.mrs.lib.builder_utils as BUILDUTILS

#reload(RIGSHAPES)
#=============================================================================================================
#>> Block Settings
#=============================================================================================================
__version__ = cgmGEN.__RELEASESTRING
__autoForm__ = False
__component__ = True
__menuVisible__ = True
__baseSize__ = 10,10,10
__l_rigBuildOrder__ = ['rig_dataBuffer',
                       'rig_skeleton',
                       'rig_shapes',
                       'rig_controls',
                       'rig_frame',
                       'rig_cleanUp']

#=============================================================================================================
#>> Profiles 
#=============================================================================================================

d_build_profiles = {'unityLow':{'default':{}},
                    'unityMed':{'default':{}},
                    'unityHigh':{'default':{}},
                    'feature':{'shared':{'dynParentScaleMode':'space',
                                           'scaleSetup':True}},
                    
                    'unityToon':{'shared':{'dynParentScaleMode':'space',
                                           'scaleSetup':True}},
                    'unityToonMobile':{'shared':{'dynParentScaleMode':'space',
                                                 'scaleSetup':True}}}


d_attrStateMask = {'define':[],
                   'form':['loftList','basicShape','shapersAim'],
                   'prerig':['addScalePivot','addPivot','pivotDriverSetup'],
                   'skeleton':['hasJoint'],
                   'proxySurface':['proxyShape','proxyType','proxy','proxySetColorAdded'],
                   'rig':['rotPivotPlace','dynParentMode','dynParentScaleMode','mirrorSetup'],
                   'vis':[]}

l_createUI_attrs = ['attachPoint','attachIndex','buildSDK','mirrorSetup',
                    'addCog','addPivot','addScalePivot','addAim','numSubShapers','loftShape',
                    'basicShape','proxyShape','rotPivotPlace','loftSetup','scaleSetup',
                    'dynParentMode','dynParentScaleMode']

d_block_profiles = {

    'basicShape':{
        'proxyShape':'cube',
        'basicShape':'cube',          
        'loftShape':'square',
        'numShapers':2,
        'numSubShapers':1,        
        'shapersAim':'toEnd',
        'rotPivotPlace':'jointHelper',
        'shapeDirection':'y+',            
        #'loftSetup':'default',
        'addPivot':False,            
        'baseSize':[10,10,10],
         },
    'snapPoint':{
                 'rotPivotPlace':'jointHelper',
                 'meshBuild':False,
                 'addCog':None,#Putting None, hides this from our create UI
                 'addAim':None,
                 'numShapers':None,
                 'numSubShapers':None,                 
                 'rotPivotPlace':None,
                 },
    'formShape':{'proxyShape':'shapers',
                'loftShape':'square',
                'numShapers':3,
                'numSubShapers':1,
                'shapersAim':'toEnd',
                'loftSetup':'loftList',
                'rotPivotPlace':'jointHelper',
                'shapeDirection':'y+',
                'baseSize':[10,10,20],
                'loftShape':'circle',
                'addPivot':False,
                'loftList':['circle','circle','circle','circle']
                },
    'box':{'proxyShape':'shapers',
           'loftShape':'square',
           'numShapers':2,
           'numSubShapers':None,                            
           'shapersAim':'toEnd',
           'rotPivotPlace':'jointHelper',
           'shapeDirection':'y+',            
           'loftSetup':'default',
           'addPivot':True,            
           'baseSize':[10,10,10],
           'basicShape':None,
           'proxyShape':None,
            },
    'sphere':{
        'basicShape':'sphere',
        'proxyShape':'sphere',
        'rotPivotPlace':'jointHelper',
        'shapeDirection':'y+',        
        'cgmName':'sphere',
        'loftSides':10,
        'loftSplit':10,
        'baseSize':[10,10,10],
        'numShapers':None,
        'numSubShapers':None,                         
        'loftSetup':None,        
        },    
}

#=============================================================================================================
#>> Attrs 
#=============================================================================================================

l_attrsStandard = ['side',
                   'position',
                   'hasJoint',
                   'basicShape',
                   'attachPoint',
                   'attachIndex',
                   'blockState_BUFFER',
                   #'addPivot',
                   'addCog',
                   'buildSDK',
                   'addScalePivot',
                   'proxy',
                   'proxyType',
                   'proxySetColorAdded',
                   'buildSDK',
                   'numShapers',
                   'numSubShapers',
                   'numSpacePivots',
                   'blockProfile',
                   'loftSides',
                   'loftSplit',
                   'loftShape',
                   'loftDegree',
                   'loftList',
                   'visLabels',
                   'jointRadius',
                   'spaceSwitch_direct',
                   'scaleSetup',                   
                   #'buildProfile',
                   'controlOffsetMult',                   
                   'visMeasure',
                   'visProximityMode',
                   'shapeDirection',
                   'meshBuild',
                   'proxyGeoCap',
                   'dynParentModeEnabled',
                   'moduleTarget']

d_attrsToMake = {'axisAim':":".join(CORESHARE._l_axis_by_string),
                 'axisUp':":".join(CORESHARE._l_axis_by_string),
                 'rotPivotPlace':'handle:jointHelper:cog',
                 'loftSetup':'default:loftList',
                 'parentToDriver':'bool',
                 'addPivot':'none:simple:wobbleAdd:wobbleOnly:ballRotate',
                 'addAim':'none:default:handle',
                 'mirrorSetup':'auto:on:off',
                 'pivotDriverSetup':'default:dynParent',
                 
                 'parentVisAttr':'bool',
                 'proxySetColorAdded':'bool',
                 'proxyShape':'cube:sphere:cylinder:cone:torus:shapers:geoOnly',
                 #'pivotSetup':'simple:wobble',
                 'targetJoint':'messageSimple',
                 'formAim':'none:simple:chain',
                 'shapersAim':'none:chain:orientToHandle',
                 'shapersAimUp':'none:handle:blockOrient',
                 'dynParentMode':'space:orient:follow:point',
                 'dynParentScaleMode':'off:link:space',
                 'rootJoint':'messageSimple'}

d_defaultSettings = {'version':__version__,
                     'hasJoint':True,
                     'basicShape':5,
                     'addAim':False,
                     'addCog':False,
                     'shapeDirection':2,
                     'controlOffsetMult':1.0,
                     'dynParentModeEnabled':True,
                     'pivotDriverSetup':'default',
                     'axisAim':2,
                     'axisUp':4,
                     'addScalePivot':False,
                     'buildSDK':0,
                     'attachPoint':'end',
                     'rotPivotPlace':0,
                     'visLabels':True,
                     'loftSides': 10,
                     'loftSplit':1,
                     'rotPivotPlace':'jointHelper',
                     'visJointHandle':1,
                     'proxy':1,
                     'numShapers':2,
                     'numSubShapers':1,
                     'jointRadius':.1,
                     'proxyGeoCap':'both',
                     'meshBuild':True,
                     'scaleSetup':False,
                     'dynParentMode':'space',
                     'dynParentScaleMode':'off',
                     'loftList':['square','circle','square'],
                     'baseDat':{'lever':[0,0,-1],'aim':[0,0,1],'up':[0,1,0],'end':[0,0,1]},
                     'proxyType':1,
                     'proxySetColorAdded':True,
                     'formAim':'simple',
                     'shapersAim':'chain',
                     'shapersAimUp':'handle'}

#=============================================================================================================
#>> Wiring 
#=============================================================================================================
d_wiring_prerig = {'msgLinks':['moduleTarget','prerigNull']}
d_wiring_form = {'msgLinks':['formNull'],
                 'msgLists':['formStuff'],
                 'optional':['formStuff','noTransFormNull']}
d_wiring_define = {'msgLinks':['defineNull'],
                   'msgLists':['defineStuff'],
                   'optional':['defineStuff']}


#=============================================================================================================
#>> AttrMask 
#=============================================================================================================
_d_attrStateOn = {0:['basicShape','shapeDirection'],
                  1:['hasJoint'],
                  2:['rotPivotPlace'],
                  3:[],
                  4:[]}

d_attrProfileMask = {'simple':['proxyShape','loftList','shapersAim','loftSetup',
                            'loftShape','numSubShapers','numShapers'],
                     'shaperList':['proxyShape','basicShape'],
                     'snapPoint':['proxyShape','loftList','shapersAim','loftSetup',
                                  'loftDegree','loftSides','loftSplit',
                            'loftShape','numSubShapers','numShapers'],
                     'shapers':['proxyShape','basicShape']}
for k in 'sphere','cone':
    d_attrProfileMask[k] = d_attrProfileMask['simple']

#=============================================================================================================
#>> UI
#=============================================================================================================
def proxyGeo_getGroup(self,select=False):
    _str_func = 'get_proxyGeoGroup'    
    log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)    
    mGroup = self.getMessageAsMeta('proxyGeoGroup')
    log.debug(mGroup)
    if select:
        mc.select(mGroup.mNode)
    return mGroup

def proxyGeo_lock(self,arg=None):
    """Toggle (arg=None) or set selectability of the form proxyGeo group via overrideEnabled.

    Non-shapers forms drive overrideDisplayType from the block's proxyLock; shapers forms leave it
    unwired, so set it to reference (2) when locking or the toggle would do nothing.
    """
    _str_func = 'proxyGeo_lock'
    mGroup = proxyGeo_getGroup(self)
    if not mGroup:
        return log.error("|{0}| >> [{1}] No proxyGeoGroup. Is the block in form state?".format(_str_func,self.p_nameShort))
    if arg is None:
        arg = not mGroup.overrideEnabled
    if arg and not ATTR.get_driver(mGroup.mNode,'overrideDisplayType'):
        mGroup.overrideDisplayType = 2
    mGroup.overrideEnabled = arg
    log.debug("|{0}| >> {1} locked: {2}".format(_str_func,mGroup.p_nameShort,bool(arg)))
    return arg

def _proxy_geo_under_group(str_group, str_node):
    """True when str_node sits anywhere below str_group (any depth, not just direct child)."""
    _l_grp = mc.ls(str_group, long=True)
    _l_node = mc.ls(str_node, long=True)
    if not _l_grp or not _l_node:
        return False
    return _l_node[0].startswith(_l_grp[0] + '|')

def proxyGeo_getGroupGeo(self):
    """Every mesh/nurbsSurface transform under the proxyGeo group, any parentage. Returns ml_geo (dag order)."""
    mGroup = proxyGeo_getGroup(self)
    if not mGroup:
        return []
    l_shapes = mc.listRelatives(mGroup.mNode, allDescendents=True, fullPath=True,
                                type=['mesh','nurbsSurface']) or []
    l_trans = []
    for str_shape in reversed(l_shapes):#listRelatives ad is deepest-first
        if mc.getAttr("{0}.intermediateObject".format(str_shape)):
            continue
        str_trans = mc.listRelatives(str_shape, parent=True, fullPath=True)[0]
        if str_trans not in l_trans:
            l_trans.append(str_trans)
    if not l_trans:
        return []
    return cgmMeta.validateObjListArg(l_trans, 'cgmObject')

def proxyGeo_refresh(self):
    """
    Resync proxyMeshGeo with the proxyGeo group: append any geo under the group (nested under other geo
    included) that isn't listed. Keeps existing entries outside the group (shapers form loft proxyHelper).
    """
    _str_func = 'proxyGeo_refresh'
    _short = self.p_nameShort
    mGroup = proxyGeo_getGroup(self)
    if not mGroup:
        log.error("|{0}| >> [{1}] No proxyGeoGroup. Is the block in form state?".format(_str_func,_short))
        return []
    ml_current = self.msgList_get('proxyMeshGeo') or []
    l_current = [mObj.mNode for mObj in ml_current]
    ml_added = []
    for mGeo in proxyGeo_getGroupGeo(self):
        if mGeo.mNode in l_current:
            continue
        self.msgList_append('proxyMeshGeo',mGeo,'block')
        ml_added.append(mGeo)
        log.info("|{0}| >> [{1}] added: {2}".format(_str_func,_short,mGeo.p_nameShort))
    log.info("|{0}| >> [{1}] proxyMeshGeo: {2} existing | {3} added".format(_str_func,_short,
                                                                             len(ml_current),len(ml_added)))
    return self.msgList_get('proxyMeshGeo')

def _proxy_geo_duplicate_piece(mGeo, mBlock=None):
    """Duplicate one proxy geo piece without its child transforms (nested geo is its own msgList entry).
    When the block keeps its own materials, referenced shading is swapped for scene-local copies."""
    mDup = mGeo.doDuplicate(po=False, ic=False, children=False)#ic=False: don't keep the source's 'block' msg link
    if mBlock and BLOCKUTILS.block_proxy_skip_shader_assignment(mBlock):
        SHADERS.shadingEngines_localize([mDup.mNode])
    return mDup

def proxyGeo_localizeMaterials(self):
    """
    Swap referenced materials on all geo under the proxyGeo group for scene-local duplicate shading networks,
    so proxy/puppet meshes survive the source reference being unloaded or removed.
    """
    _str_func = 'proxyGeo_localizeMaterials'
    ml_geo = proxyGeo_getGroupGeo(self)
    if not ml_geo:
        log.error("|{0}| >> [{1}] No geo under proxyGeoGroup.".format(_str_func,self.p_nameShort))
        return {}
    return SHADERS.shadingEngines_localize([mGeo.mNode for mGeo in ml_geo])

def proxyGeo_validate(self):
    """
    Bring the proxyGeo group's geo up to date: resync proxyMeshGeo with everything under the group (nested
    included), then, when the block keeps its own materials (proxySetColorAdded off), localize referenced shading.
    """
    _str_func = 'proxyGeo_validate'
    _short = self.p_nameShort
    if not proxyGeo_getGroup(self):
        log.error("|{0}| >> [{1}] No proxyGeoGroup. Is the block in form state?".format(_str_func,_short))
        return False
    ml_geo = proxyGeo_refresh(self)
    if BLOCKUTILS.block_proxy_skip_shader_assignment(self):
        d_local = proxyGeo_localizeMaterials(self)
        _matMsg = "{0} referenced SG(s) localized".format(len(d_local))
    else:
        _matMsg = "materials skipped (proxySetColorAdded on, cgm proxy shaders are used)"
    log.info("|{0}| >> [{1}] proxyMeshGeo: {2} | {3}".format(_str_func,_short,len(ml_geo or []),_matMsg))
    return True

_PROXY_GEO_OVERRIDE_PLUGS = (
    'overrideEnabled', 'overrideVisibility', 'overrideDisplayType',
    'overrideColor', 'overrideRGBColors',
)

def _proxy_geo_unlock_for_edit(mObj):
    """Unlock / disconnect override attrs on imported geo before proxy coloring."""
    _node = mObj.mNode
    try:
        mObj.dagLock(False)
    except Exception:
        pass
    for _plug in _PROXY_GEO_OVERRIDE_PLUGS:
        _full = '{0}.{1}'.format(_node, _plug)
        if not mc.objExists(_full):
            continue
        try:
            ATTR.break_connection(_node, _plug)
        except Exception:
            pass
        try:
            mc.setAttr(_full, lock=False)
        except Exception:
            pass
    for _shape in TRANS.shapes_get(_node, True) or []:
        for _plug in _PROXY_GEO_OVERRIDE_PLUGS:
            _full = '{0}.{1}'.format(_shape, _plug)
            if not mc.objExists(_full):
                continue
            try:
                ATTR.break_connection(_shape, _plug)
            except Exception:
                pass
            try:
                mc.setAttr(_full, lock=False)
            except Exception:
                pass

def _proxy_geo_finish_piece(self, mProxy, mParent):
    """Finish one proxy geo copy as a block-owned piece: validate as cgmObject, unlock override attrs,
    color (cgm proxy shaders) or localize shading per block_proxy_skip_shader_assignment, parent under
    mParent, append to proxyMeshGeo, rename *_proxyGeo. Shared by proxyGeo_add and blockDuplicate_post."""
    mProxy = cgmMeta.validateObjArg(mProxy,'cgmObject',setClass=True)
    _proxy_geo_unlock_for_edit(mProxy)
    if not BLOCKUTILS.block_proxy_skip_shader_assignment(self):
        CORERIG.colorControl(mProxy.mNode,self.UTILS.get_side(self),'main',transparent = True)
    else:
        SHADERS.shadingEngines_localize([mProxy.mNode])
    mProxy.p_parent = mParent
    self.msgList_append('proxyMeshGeo',mProxy,'block')
    mProxy.rename("{0}_proxyGeo".format(mProxy.p_nameBase))
    return mProxy

def proxyGeo_add(self,arg = None):
    _str_func = 'proxyGeo_add'
    if not arg:
        arg = mc.ls(sl=1)
    ml_stuff = cgmMeta.validateObjListArg(arg)
    if not ml_stuff:
        return log.error("|{0}| add | Nothing selected and no arg offered ".format(self.p_nameShort))
    mProxyGeoGrp = proxyGeo_getGroup(self)
    ml_proxies = []

    for mObj in ml_stuff:
        mProxy = mObj.doDuplicate(po=False)
        ml_proxies.append(_proxy_geo_finish_piece(self,mProxy,mProxyGeoGrp))

def proxyGeo_remove(self,arg = None):
    _str_func = 'proxyGeo_remove'
    if not arg:
        arg = mc.ls(sl=1)
    ml_stuff = cgmMeta.validateObjListArg(arg)
    if not ml_stuff:
        return log.error("|{0}| remove | Nothing selected and no arg offered ".format(self.p_nameShort))
    mProxyGeoGrp = proxyGeo_getGroup(self)
    ml_proxies = []
    _side = self.UTILS.get_side(self)
    
    for mObj in ml_stuff:
        if self.msgList_remove('proxyMeshGeo',mObj):
            mObj.p_parent = False
            mObj.rename(mObj.p_nameBase.replace('proxyGeo','geo'))
            mObj.overrideEnabled = 0
            for mShape in mObj.getShapes(asMeta=1):
                mShape.overrideEnabled = 0
                
def proxyGeo_clearPieces(self, delete=False):
    """Release every proxyMeshGeo entry and purge the msgList. This is the 'clean' step of proxyGeo_replace,
    shared with blockDuplicate_post. Returns the released ml_pieces.
    delete=False (Replace): unparent to world, rename *_REMOVED, keep the nodes in the scene.
    delete=True (duplicate/mirror): delete the nodes. The default proxy piece (form cube/shape) is also in
    formHandles (its 'proxyHelper'/'handle' msg links die with the node), so it's removed from formHandles
    first and the list cleaned; nothing is left on a dead slot."""
    ml_current = self.msgList_get('proxyMeshGeo') or []
    self.msgList_purge('proxyMeshGeo')
    for mObj in ml_current:
        if delete:
            self.msgList_remove('formHandles', mObj)
            mObj.delete()
        else:
            mObj.p_parent = False
            mObj.rename("{0}_REMOVED".format(mObj.p_nameBase))
    if delete:
        self.msgList_clean('formHandles')
    return ml_current

def _proxy_geo_mirror_piece(mGeo):
    """Reflect one proxy geo copy across the world YZ plane (x -> -x), the plane and origin
    BLOCKUTILS.controls_mirror uses (reflectionVector (1,0,0)). Convention matches CORERIG.mirror_controlShape:
    negative-scale group, unparent, freeze, so no negative scale is left behind. Poly normals flip only when
    the freeze sees a negative scale (makeIdentity normal=2). Pivot moves to the reflected old pivot.
    Leaves mGeo in the world; the caller reparents. nurbsSurface: reflected, normal direction not corrected."""
    _node = mGeo.mNode
    _piv = mc.xform(_node, q=True, ws=True, rp=True)
    _grp = mc.group(em=True, world=True)
    try:
        mc.setAttr('{0}.scaleX'.format(_grp), -1)
        _node = mc.parent(_node, _grp)[0]
        _node = mc.parent(_node, world=True)[0]
        mc.makeIdentity(_node, apply=True, translate=True, rotate=True, scale=True, normal=2)
        TRANS.pivots_set(_node, [-_piv[0], _piv[1], _piv[2]])
    finally:
        mc.delete(_grp)
    return mGeo

def blockDuplicate_post(self, mSrc, mirror=False):
    """Block duplicate / mirror hook (BLOCKUTILS.duplicate after blockDat_load; BLOCKUTILS.blockMirror_create
    after controls_mirror). self is the NEW block, mSrc the source. Copies mSrc's added proxy geo (its
    proxyMeshGeo pieces under the proxyGeo group, nesting kept) onto self. mirror=True reflects each copy
    across world x=0, matching the controls mirror. blockDat does not carry scene geo and the new block's
    form builds an empty group."""
    _str_func = 'blockDuplicate_post'
    mGroup = proxyGeo_getGroup(self)
    ml_srcPieces = mSrc.msgList_get('proxyMeshGeo') or []
    log.info("|{0}| >> src: [{1}] | new: [{2}] | mirror: {3} | src pieces: {4} | new proxyGeoGroup: {5}".format(
        _str_func,mSrc.p_nameShort,self.p_nameShort,mirror,len(ml_srcPieces),
        mGroup.p_nameShort if mGroup else None))
    if not mGroup:
        return log.warning("|{0}| >> [{1}] new block has no proxyGeoGroup (below form state). Proxy geo not copied.".format(
            _str_func,self.p_nameShort))
    l_srcGeo = [mObj.mNode for mObj in ml_srcPieces]
    if ml_srcPieces:
        #The new form built its default proxy geo (proxyHelper cube/shape, or the shapers loft mesh) into proxyMeshGeo.
        #Source geo (default and/or added; e.g. after Replace) is copied below, so clear the default with Replace's clear step, deleting it.
        _proxyShape = self.getEnumValueString('proxyShape')#same read as form()/prerig
        _b_delete = _proxyShape == 'geoOnly'#geoOnly: geo is user-supplied only; other shapes keep Replace's *_REMOVED release
        l_cleared = [mObj.p_nameShort for mObj in (self.msgList_get('proxyMeshGeo') or [])]#names before clear
        proxyGeo_clearPieces(self, delete=_b_delete)
        log.info("|{0}| >> [{1}] proxyShape: {2} | {3} {4} default proxy geo piece(s) before copy: {5}".format(
            _str_func,self.p_nameShort,_proxyShape,'deleted' if _b_delete else 'released (*_REMOVED)',
            len(l_cleared),l_cleared))
    md_copyBySrc = {}#source piece .mNode -> its copy (source pieces aren't reparented here, so paths are stable)
    ml_copies = []
    ml_srcGroupGeo = proxyGeo_getGroupGeo(mSrc)#dag order: parents before children
    log.info("|{0}| >> src mesh/nurbsSurface under its proxyGeoGroup: {1}".format(_str_func,len(ml_srcGroupGeo)))
    for mGeo in ml_srcGroupGeo:
        if mGeo.mNode not in l_srcGeo:
            continue
        mGeoParent = mGeo.getParent(asMeta=True)
        mCopyParent = md_copyBySrc.get(mGeoParent.mNode) if mGeoParent else None#None when parent is the group
        #No mBlock here: shading is handled once, in _proxy_geo_finish_piece
        mCopy = _proxy_geo_duplicate_piece(mGeo)
        if mirror:
            _proxy_geo_unlock_for_edit(mCopy)
            mCopy.p_parent = False#world first: the reflection is independent of the source parent chain
            _proxy_geo_mirror_piece(mCopy)
        md_copyBySrc[mGeo.mNode] = _proxy_geo_finish_piece(self, mCopy, mCopyParent or mGroup)
        ml_copies.append(md_copyBySrc[mGeo.mNode])
    log.info("|{0}| >> [{1}] copied {2} proxy geo piece(s) from [{3}]".format(
        _str_func,self.p_nameShort,len(ml_copies),mSrc.p_nameShort))
    return ml_copies

def proxyGeo_replace(self,arg = None):
    _str_func = 'get_proxyGeoGroup'
    
    if not arg:
        arg = mc.ls(sl=1)
    ml_stuff = cgmMeta.validateObjListArg(arg)
    if not ml_stuff:
        return log.error("|{0}| add | Nothing selected and no arg offered ".format(self.p_nameShort))
    
    mProxyGeoGrp = proxyGeo_getGroup(self)
    proxyGeo_clearPieces(self)
    proxyGeo_add(self,ml_stuff)
    

def uiBuilderMenu(self,parent = None):
    #uiMenu = mc.menuItem( parent = parent, l='Head:', subMenu=True)
    _short = self.p_nameShort
    
    mc.menuItem(en=False,divider=True,
                label = "Handle Geo")
    
    mc.menuItem(ann = '[{0}] Report proxy geo group'.format(_short),
                c = cgmGEN.Callback(proxyGeo_getGroup,self),
                label = "Report Group")
    mc.menuItem(ann = '[{0}] Add selected to proxy geo proxy group'.format(_short),
                c = cgmGEN.Callback(proxyGeo_add,self),
                label = "Add selected")
    mc.menuItem(ann = '[{0}] REPLACE existing geo with selected'.format(_short),
                c = cgmGEN.Callback(proxyGeo_replace,self),
                label = "Replace with selected")
    mc.menuItem(ann = '[{0}]Remove selected to proxy geo proxy group'.format(_short),
                c = cgmGEN.Callback(proxyGeo_remove,self),
                label = "Remove selected")        
    mc.menuItem(ann = '[{0}] Select Geo Group'.format(_short),
                c = cgmGEN.Callback(proxyGeo_getGroup,self,True),
                label = "Select Group")
    mc.menuItem(ann = '[{0}] Validate proxy geo: add any geo under the group (nested included) to the list; localize referenced materials when proxySetColorAdded is off'.format(_short),
                c = cgmGEN.Callback(proxyGeo_validate,self),
                label = "Validate Geo")
    mc.menuItem(ann = '[{0}] Toggle proxy geo group lock (selectable vs reference)'.format(_short),
                c = cgmGEN.Callback(proxyGeo_lock,self,None),
                label = "Toggle Lock")

    mc.menuItem(en=True,divider = True,
                label = "Utilities")
    _sub = mc.menuItem(en=True,subMenu = True,tearOff=True,
                       label = "State Picker")
    
    self.atUtils('uiStatePickerMenu',parent)
    
    #self.UTILS.uiBuilderMenu(self,parent)
    
    return



#=============================================================================================================
#>> Define
#=============================================================================================================
def define(self):
    try:
        _str_func = 'define'
        _short = self.mNode
        
        for a in 'baseAim','baseSize','baseUp':
            if ATTR.has_attr(_short,a):
                ATTR.set_hidden(_short,a,True)    
        
        ATTR.set_min(_short,'numShapers',2)
        ATTR.set_min(_short,'numSubShapers',0)
        
        ATTR.set_alias(_short,'sy','blockScale')    
        self.setAttrFlags(attrs=['sx','sz','sz'])
        self.doConnectOut('sy',['sx','sz'])    
    
        _shapes = self.getShapes()
        if _shapes:
            log.debug("|{0}| >>  Removing old shapes...".format(_str_func))        
            mc.delete(_shapes)
            mDefineNull = self.getMessageAsMeta('defineNull')
            if mDefineNull:
                log.debug("|{0}| >>  Removing old defineNull...".format(_str_func))
                mDefineNull.delete()
    
        _size = self.atUtils('defineSize_get')
    
        #_sizeSub = _size / 2.0
        log.debug("|{0}| >>  Size: {1}".format(_str_func,_size))        
        _crv = CURVES.create_fromName(name='locatorForm',
                                      direction = 'z+', size = _size * .5)
    
        SNAP.go(_crv,self.mNode,)
        CORERIG.override_color(_crv, 'white')
        CORERIG.shapeParent_in_place(self.mNode,_crv,False)
        mHandleFactory = self.asHandleFactory()
        self.addAttr('cgmColorLock',True,lock=True,hidden=True)    
        mDefineNull = self.atUtils('stateNull_verify','define')
        md_handles = {}
        
        if self.blockProfile not in ['snapPoint']:
            #Get our base attr dat ============================================================
            """_d_baseDatFromDirection = {'x+':{'end':[1,0,0],'up':[0,1,0]},
                                       'x-':{'end':[-1,0,0],'up':[0,1,0]},
                                       'y+':{'end':[0,1,0],'up':[0,0,-1]},
                                       'y-':{'end':[0,-1,0],'up':[0,0,-1]},
                                       'z+':{'end':[0,0,1],'up':[0,1,0]},
                                       'z-':{'end':[0,0,-1],'up':[0,1,0]}}
            _shapeDirection = self.getEnumValueString('shapeDirection')
    
    
            _dBase.update(_d_baseDatFromDirection.get(_shapeDirection,{}))
            _dBase['lever'] = [-1 * v for v in _dBase['end']]
            self.baseDat = _dBase        """
            _dBase = self.baseDat
    
            self.atUtils('shapeDirection_toBaseDat')
            
            #Aim Controls ==================================================================
            _d = {'aim':{'color':'yellowBright','defaults':{'tz':2}},
                  'start':{'color':'white'},
                  'end':{'color':'blueBright','defaults':{'tz':1}},
                  'up':{'color':'greenBright','defaults':{'ty':.5}},
                  'lever':{'color':'purple','defaults':{'tz':-.25}}}
        
            md_handles = {}
            md_vector = {}
        
            _l_order = ['aim','end','up','start']
            
            #reload(self.UTILS)
            _resDefine = self.UTILS.create_defineHandles(self, _l_order,
                                                         _d, _size,
                                                         rotVecControl=True,
                                                         startScale=True,
                                                         blockUpVector = _dBase['up'])
            
           
            
            #'baseDat':{'lever':[0,0,-1],'aim':[0,0,1],'up':[0,1,0]},
            
            self.UTILS.define_set_baseSize(self)
            
            md_vector = _resDefine['md_vector']
            md_handles = _resDefine['md_handles']
            
            mAimGroup = mDefineNull.doCreateAt('null',setClass='cgmObject')
            mAimGroup.p_parent = mDefineNull
            mAimGroup.rename('aim_null')
            mAimGroup.doConnectIn('visibility',"{0}.addAim".format(self.mNode))
        
            md_handles['aim'].p_parent = mAimGroup
            #md_vector['aim'].p_parent = mAimGroup
            
            
            _l_walkOrder = ['end','start','lever','aim','up','rp']
            ml_walk = []
            for k in _l_walkOrder:
                v = md_handles.get(k)
                if v:
                    ml_walk.append(v)
            ml_walk.append(self)
            
            self.UTILS.controller_walkChain(self,ml_walk,'define')
            
        
        self.UTILS.rootShape_update(self)        
        _dat = self.baseDat
        _dat['baseSize'] = self.baseSize
        self.baseDat = _dat
        
        
        for tag,mHandle in list(md_handles.items()):
            if cgmGEN.__mayaVersion__ >= 2018:
                mController = cgmMeta.controller_get(mHandle)
                
                try:
                    ATTR.connect("{0}.visProximityMode".format(self.mNode),
                             "{0}.visibilityMode".format(mHandle.mNode))    
                except Exception as err:
                    log.error(err)
                
                self.msgList_append('defineStuff',mController)
                
        
        BLOCKSHAPES.addJointRadiusVisualizer(self, mDefineNull)
        
        #self.doConnectIn('baseSizeX',"{0}.width".format(_end))
        #self.doConnectIn('baseSizeY',"{0}.height".format(_end))
        #self.doConnectIn('baseSizeZ',"{0}.length".format(_end))        
    
        #mLeverGroup = mDefineNull.doCreateAt('null',setClass='cgmObject')
        #mLeverGroup.p_parent = mDefineNull
        #mLeverGroup.rename('lever_null')
        #mLeverGroup.doConnectIn('visibility',"{0}.buildLeverBase".format(self.mNode))
    
        #md_handles['lever'].p_parent = mLeverGroup
        #md_vector['lever'].p_parent = mLeverGroup
    
        #Rotate Plane ======================================================================
        """
            {'md_handles':md_handles,
            'ml_handles':ml_handles,
            'md_vector':md_vector,
            'md_jointLabels':md_jointLabels}
            """    

        #self.setAttrFlags(attrs=['translate','rotate','sx','sz'])
        #self.doConnectOut('sy',['sx','sz'])
        #ATTR.set_alias(_short,'sy','blockScale')
        
        #ATTR.set(self.vectorUpHelper.mNode,'sy', MATH.average(md_handles['end'].width,md_handles['end'].height))
        #self.vectorUpHelper.scale = MATH.average(md_handles['end'].width,md_handles['end'].height)
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

#=============================================================================================================
#>> Form
#=============================================================================================================
def formDelete(self):
    _str_func = 'formDelete'
    log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
    log.debug("{0}".format(self))
    
    if self.blockProfile not in ['snapPoint']:
        for k in ['end','rp','up','lever','aim','start']:
            mHandle = self.getMessageAsMeta("define{0}Helper".format(k.capitalize()))
            if mHandle:
                l_const = mHandle.getConstraintsTo()
                if l_const:
                    log.debug("currentConstraints...")
                    pos = mHandle.p_position
                    
                    for i,c in enumerate(l_const):
                        log.debug("{0} : {1}".format(i,c))
                        if not mc.ls(c,type='aimConstraint'):
                            mc.delete(c)
                    mHandle.p_position = pos
                    
                if k == 'end':
                    #_end = mHandle.mNode
                    #self.doConnectIn('baseSizeX',"{0}.width".format(_end))
                    #self.doConnectIn('baseSizeY',"{0}.height".format(_end))
                    #self.doConnectIn('baseSizeZ',"{0}.length".format(_end))
                    _end = mHandle.mNode                    
                    _baseSize = []
                    for a in 'width','height','length':
                        _baseSize.append(ATTR.get(_end,a))
                    self.baseSize = _baseSize
                    _dat = self.baseDat
                    _dat['baseSize'] = self.baseSize
                    self.baseDat = _dat
                
                    
                mHandle.v = True
                mHandle.template = False
                
            mHandle = self.getMessageAsMeta("vector{0}Helper".format(k.capitalize()))
            if mHandle:
                mHandle.template=False
            
        self.defineLoftMesh.v = True
        self.defineLoftMesh.template = False
        
    mFormNull = self.getMessageAsMeta('formNull')
    if mFormNull:
        mFormNull.delete
        
    mNoTransformNull = self.getMessageAsMeta('noTransFormNull')
    if mNoTransformNull:
        mNoTransformNull.delete()
        
        

def form(self):
    _str_func = 'form'        
    _short = self.mNode
    _shape = self.getEnumValueString('basicShape')
    
    mFormNull = BLOCKUTILS.formNull_verify(self)
    
    if self.blockProfile in ['snapPoint']:
        return True

    mHandleFactory = self.asHandleFactory(self)
    _shapeDirection = self.getEnumValueString('shapeDirection')
    _proxyShape = self.getEnumValueString('proxyShape')
    _side = self.UTILS.get_side(self)

    #If we have a loftList setup, we need to validate those attributes
    _int_shapers = self.numShapers
    for a in 'XYZ':ATTR.break_connection(self.mNode,'baseSize'+a)
    
    
    #LenSub shapers -------------------------------------------------------------------
    _cnt = self.numShapers-1
    _dat = self.datList_get('numSubShapers')
    _diff = _cnt - len(_dat)
    if len(_dat) < _cnt:
        #l_subs = [self.numSubShapers for i in xrange(self.numShapers-1)]
        for i in range(0,_diff):
            self.datList_append('numSubShapers', self.numSubShapers)
            
    
    _loftSetup = self.getEnumValueString('loftSetup')

    if _loftSetup == 'loftList':
        log.debug("loftList | attr validation"+ '-'*60)            
        l_loftList = ATTR.datList_get(_short,'loftList',enum=True)
        if len(l_loftList) > _int_shapers:
            log.debug("loftList | cleaning")
            _d_attrs = ATTR.get_sequentialAttrDict(_short, 'loftList')
            for i in range(len(l_loftList) - _int_shapers):
                ATTR.delete(_short,_d_attrs[i+_int_shapers] )

        v = self.loftShape
        _enum_loftShape = BLOCKSHARE._d_attrsTo_make['loftShape']
        for i in range(_int_shapers):
            str_attr = "loftList_{0}".format(i)
            if not ATTR.has_attr(_short,str_attr):
                self.addAttr(str_attr, v, attrType = 'enum',
                             enumName= _enum_loftShape,
                             keyable = False)
            else:
                strValue = ATTR.get_enumValueString(_short,str_attr)
                self.addAttr(str_attr,initialValue = v, attrType = 'enum', enumName= _enum_loftShape, keyable = False)
                if strValue:
                    ATTR.set(_short,str_attr,strValue)

    #Create temple Null  ==================================================================================
    
    
    mGeoGroup = self.doCreateAt(setClass='cgmObject')
    mGeoGroup.rename("proxyGeo")
    mGeoGroup.parent = mFormNull
    #mGeoProxies.parent = mFormNull

    #_bb = DIST.get_bb_size(self.mNode,True)

    mGeoGroup.connectParentNode(self, 'rigBlock','proxyGeoGroup') 
    

    #BaseDat ==================================================================================
    mDefineEndObj = self.defineEndHelper
    mDefineUpObj = self.defineUpHelper        
    self.defineLoftMesh.v = 0
    mRootUpHelper = self.defineUpHelper    
    #_mVectorAim = MATH.get_obj_vector(self.vectorEndHelper.mNode,asEuclid=True)
    _mVectorAim = MATH.get_vector_of_two_points(self.p_position, mDefineEndObj.p_position,True)
    _mVectorUp = MATH.get_obj_vector(mRootUpHelper.mNode,'y+',asEuclid=True)    

    mDefineStartObj = self.defineStartHelper
    _l_basePos = [self.p_position]
    
    md_vectorHandles = {}
    md_defineHandles = {}
    #Form our vectors
    for k in ['end','rp','up','aim','start']:
        mHandle = self.getMessageAsMeta("vector{0}Helper".format(k.capitalize()))    
        if mHandle:
            log.debug("define vector: {0} | {1}".format(k,mHandle))            
            mHandle.template=True
            md_vectorHandles[k] = mHandle
            
        mHandle = self.getMessageAsMeta("define{0}Helper".format(k.capitalize()))    
        if mHandle:
            log.debug("define handle: {0} | {1}".format(k,mHandle))                        
            md_defineHandles[k] = mHandle
            
            if k not in ['aim']:
                mHandle.v=False
            
            if k in ['end']:
                mHandle.template = True        
            #if k in ['up']:
                #mHandle.v=False

    self.atUtils('jointRadius_guess',md_defineHandles['start'].mNode)#...size our jointRadius
                

    mDefineLoftMesh = self.defineLoftMesh
    _v_range = DIST.get_distance_between_points(self.p_position,
                                                mDefineEndObj.p_position)
    #_bb_axisBox = SNAPCALLS.get_axisBox_size(mDefineLoftMesh.mNode, _v_range, mark=False)
    _size_width = mDefineEndObj.width#...x width
    _size_height = mDefineEndObj.height#
    log.debug("|{0}| >> Generating more pos dat | bbHelper: {1} | range: {2}".format(_str_func,
                                                                                     mDefineLoftMesh.p_nameShort,
                                                                                     _v_range))
    _end = DIST.get_pos_by_vec_dist(_l_basePos[0], _mVectorAim, _v_range)
    _size_length = mDefineEndObj.length#DIST.get_distance_between_points(self.p_position, _end)
    _size_handle = _size_width * 1.25
    self.baseSize = [_size_width,_size_height,_size_length]
    log.debug("|{0}| >> baseSize: {1}".format(_str_func, self.baseSize))        
    
    
    _size = self.baseSize
    _proxyShape = self.getEnumValueString('proxyShape')
    
    if _proxyShape == 'shapers':
        log.debug("|{0}| >> Shapers ...".format(_str_func)+ '-'*60)
        
        log.debug("vectorAim: {0}".format(_mVectorAim))

        pos_self = self.p_position
        pos_aim = DIST.get_pos_by_vec_dist(pos_self, _mVectorAim, 5)        
        mNoTransformNull = BLOCKUTILS.noTransformNull_verify(self,'form')
        
        _shaperAim = self.getEnumValueString('shaperAim')
        
        #Get base dat =======================================================================            
        self.defineLoftMesh.template = True
    
        log.debug("|{0}| >> neck Base dat...".format(_str_func)+ '-'*40)
        mRootUpHelper = self.vectorUpHelper    
        #_mVectorAim = MATH.get_obj_vector(self.vectorEndHelper.mNode,asEuclid=True)
        _mVectorAim = MATH.get_vector_of_two_points(self.p_position, mDefineEndObj.p_position,True)
        
        _mVectorUp = MATH.get_obj_vector(mRootUpHelper.mNode,'y+',asEuclid=True)    
        mDefineEndObj = self.defineEndHelper
        mDefineUpObj = self.defineUpHelper
    
        _v_range = DIST.get_distance_between_points(self.p_position,
                                                    mDefineEndObj.p_position)
        #_bb_axisBox = SNAPCALLS.get_axisBox_size(mDefineLoftMesh.mNode, _v_range, mark=False)
        log.debug("|{0}| >> Generating more pos dat | bbHelper: {1} | range: {2}".format(_str_func,
                                                                                         mDefineLoftMesh.p_nameShort,
                                                                                         _v_range))
        _end = DIST.get_pos_by_vec_dist(_l_basePos[0], _mVectorAim, _v_range)
        _size_handle = _size_width * 1.25
        _size_loft = MATH.smartMax(_size_width,_size_height)
    
        #self.baseSize = [_size_width,_size_height,_size_length]
        _l_basePos.append(_end)
        log.debug("|{0}| >> baseSize: {1}".format(_str_func, self.baseSize))
    
    
        #Get base dat =============================================================================        
        _b_lever = False
        md_handles = {}
        ml_handles = []
        md_loftHandles = {}
        ml_loftHandles = []
    
        _loftShapeBase = self.getEnumValueString('loftShape')
        _loftShape = 'loft' + _loftShapeBase[0].capitalize() + ''.join(_loftShapeBase[1:])
        _loftSetup = self.getEnumValueString('loftSetup')
    
        cgmGEN.func_snapShot(vars())
    
    
        #if _loftSetup == 'default':
        md_handles,ml_handles,ml_shapers,ml_handles_chain = self.UTILS.form_segment(
        self,
        aShapers = 'numShapers',aSubShapers = 'numSubShapers',
        loftShape=_loftShape,l_basePos = _l_basePos, baseSize=_size_handle,
        orientHelperPlug='orientHelper',formAim =  self.getEnumValueString('formAim'),
        shapersAim =  self.getEnumValueString('shapersAim'),shapersAimUp = self.getEnumValueString('shapersAimUp'),
        sizeWidth = _size_width, sizeLoft=_size_loft,side = _side,
        mFormNull = mFormNull,mNoTransformNull = mNoTransformNull,
        mDefineEndObj=mDefineEndObj)
        
        mOrientHelper = self.getMessageAsMeta('orientHelper')
        mUpTrans = md_defineHandles['up'].doCreateAt(setClass = True)
        mUpTrans.p_parent = mOrientHelper.mNode
        
        for mHandle in ml_handles:
            if cgmGEN.__mayaVersion__ >= 2018:
                mController = cgmMeta.controller_get(mHandle)
                
                try:
                    ATTR.connect("{0}.visProximityMode".format(self.mNode),
                             "{0}.visibilityMode".format(mHandle.mNode))    
                except Exception as err:
                    log.error(err)                                
                self.msgList_append('formStuff',mController)
        
        #>>> Connections ================================================================================
        self.msgList_connect('formHandles',[mObj.mNode for mObj in ml_handles_chain])
    
        #>>Loft Mesh ==================================================================================
        ml_curveTargets = []
        if self.numShapers:
            targets = [mObj.loftCurve.mNode for mObj in ml_shapers]
            ml_curveTargets = [mObj.loftCurve for mObj in ml_shapers]
            
            self.msgList_connect('shaperHandles',[mObj.mNode for mObj in ml_shapers])
        else:
            ml_curveTargets = [mObj.loftCurve for mObj in ml_handles_chain]            
            targets = [mObj.loftCurve.mNode for mObj in ml_handles_chain]
    
    
    
        mMesh = self.atUtils('create_prerigLoftMesh',
                             targets,
                             mFormNull,
                             'numShapers',                     
                             'loftSplit',
                             polyType='bezier',
                             baseName = self.cgmName )
        mMesh.connectParentNode(self.mNode,'handle','proxyHelper')
        self.msgList_connect('proxyMeshGeo',[mMesh])
        if not BLOCKUTILS.block_proxy_skip_shader_assignment(self):
            mHandleFactory.color(mMesh.mNode,_side,'sub',transparent=True)
    
        mNoTransformNull.v = False
        
        
        SNAP.aim_atPoint(md_handles['end'].mNode, position=_l_basePos[0], aimAxis="z-", mode='vector', vectorUp=_mVectorUp)
   
        SNAP.aim_atPoint(md_handles['start'].mNode, position=_l_basePos[-1], aimAxis="z+", mode='vector', vectorUp=_mVectorUp)
    
        #Constrain the define end to the end of the template handles
        #mc.pointConstraint(md_handles['start'].mNode,mDefineEndObj.mNode,maintainOffset=False)
        #mc.scaleConstraint([md_handles['end'].mNode,md_handles['start'].mNode],mDefineEndObj.mNode,maintainOffset=True)            
        
        self.UTILS.form_shapeHandlesToDefineMesh(self,ml_handles_chain)
        
        #mc.pointConstraint(mUpTrans.mNode,
        #                   md_defineHandles['up'].mNode,
        #                   maintainOffset = True)        
        
        self.UTILS.controller_walkChain(self,ml_handles_chain,'form')
        self.UTILS.controller_walkChain(self,ml_curveTargets,'form')
        
        
    else:
        #Base shape ========================================================================================
        log.debug("|{0}| >> Shapers ...".format(_str_func)+ '-'*60)
        _l_basePos.append(_end)
        
        if _shape in ['cube']:
            _shapeDirection = 'z+'
        elif _shape in ['semiSphere']:
            _shapeDirection = 'y+'
        
        if _shape in ['circle','square']:
            _size = [v for v in self.baseSize[:-1]] + [None]
            _shapeDirection = 'y+'
        elif _shape in ['pyramid','semiSphere','sphere']:
            _size =  [_size_width,_size_height,_size_length]
        else:
            _size =  [_size_width,_size_length,_size_height]
    
        _crv = CURVES.create_controlCurve(self.mNode, shape=_shape,
                                          direction = _shapeDirection,
                                          bakeScale=False,
                                          sizeMode = 'fixed', size =_size)
    
        mHandle = cgmMeta.validateObjArg(_crv,'cgmObject',setClass=True)
        mHandle.p_parent = mFormNull
        _pos_mid = DIST.get_average_position(_l_basePos)
        if _shape in ['pyramid','semiSphere','circle','square']:
            mHandle.p_position = _l_basePos[0]
        else:
            mHandle.p_position = _pos_mid
            
        #if _shape in ['circle']:
        #    SNAP.aim_atPoint(mHandle.mNode, _l_basePos[-1], "z+",'y-','vector', _mVectorUp)
        #else:
        if _shape in ['pyramid']:
            SNAP.aim_atPoint(mHandle.mNode, _l_basePos[-1],"z",'y+','vector', vectorUp=_mVectorUp)            
        else:
            SNAP.aim_atPoint(mHandle.mNode, _l_basePos[-1],"y",'z-','vector', vectorUp=_mVectorUp)
    
        mHandle.doStore('cgmNameModifier','main')
        mHandle.doStore('cgmType','handle')
        mHandleFactory.copyBlockNameTags(mHandle)
    
    
        CORERIG.colorControl(mHandle.mNode,_side,'main',transparent = False) 
    
        mHandleFactory.setHandle(mHandle)
    
        #self.msgList_connect('formHandles',[mHandle.mNode])
    
        #Proxy geo ==================================================================================
        #reload(CORERIG)
        if _proxyShape  == 'geoOnly':
            _proxyShape = 'cube'
            
        _proxy = CORERIG.create_proxyGeo(_proxyShape, [_size_width,_size_length,_size_height], 'y+',bakeScale=False)
        mProxy = cgmMeta.validateObjArg(_proxy[0], mType = 'cgmObject',setClass=True)
        
        mProxy.doSnapTo(mHandle.mNode)
        if _shape in ['pyramid','semiSphere','circle','square']:
            mProxy.p_position = _pos_mid
            

        SNAP.aim_atPoint(mProxy.mNode, _l_basePos[-1],"y",'z-','vector', vectorUp=_mVectorUp)        
        #mProxy.p_position = _pos_mid
        #NAP.aim_atPoint(mHandle.mNode, _l_basePos[-1], "y",'z-','vector', _mVectorUp)
        
        #SNAPCALLS.snap(mProxy.mNode,mHandle.mNode, objPivot='boundingBox',objMode='y-',targetPivot='boundingBox',targetMode='y-')
    
        if mHandle.hasAttr('cgmName'):
            ATTR.copy_to(mHandle.mNode,'cgmName',mProxy.mNode,driven='target')        
        mProxy.doStore('cgmType','proxyHelper')
        self.msgList_connect('proxyMeshGeo',[mProxy])
        
        mProxy.doName()    
    
        mProxy.p_parent = mGeoGroup
    
    
        #CORERIG.colorControl(mProxy.mNode,_side,'sub',transparent=True)
        if not BLOCKUTILS.block_proxy_skip_shader_assignment(self):
            mHandleFactory.color(mProxy.mNode,_side,'sub',transparent=True)
    
        mProxy.connectParentNode(mHandle.mNode,'handle','proxyHelper')        
        mProxy.connectParentNode(self.mNode,'proxyHelper')        
        mProxy.connectParentNode(self.mNode,'handle','proxyHelper')        
        
        self.msgList_connect('formHandles',[mHandle.mNode,mProxy.mNode])
    
        attr = 'proxy'
        self.addAttr(attr,enumName = 'off:lock:on', defaultValue = 1, attrType = 'enum',keyable = False,hidden = False)
        NODEFACTORY.argsToNodes("%s.%sVis = if %s.%s > 0"%(_short,attr,_short,attr)).doBuild()
        NODEFACTORY.argsToNodes("%s.%sLock = if %s.%s == 2:0 else 2"%(_short,attr,_short,attr)).doBuild()
                
                
        _baseDat = self.baseDat
        try:_baseDat['aHidden']
        except:_baseDat['aHidden']=[]
        
        for a in 'Vis','Lock':
            ATTR.set_hidden(_short,"{0}{1}".format(attr,a),True)
            ATTR.set_lock(_short,"{0}{1}".format(attr,a),True)
            _baseDat['aHidden'].append("{0}{1}".format(attr,a))
        self.baseDat = _baseDat
        #mProxy.resetAttrs()
        
        mGeoGroup.overrideEnabled = 1
        ATTR.connect("{0}.proxyVis".format(_short),"{0}.visibility".format(mGeoGroup.mNode) )
        ATTR.connect("{0}.proxyLock".format(_short),"{0}.overrideDisplayType".format(mGeoGroup.mNode) )        
        for mShape in mProxy.getShapes(asMeta=1):
            str_shape = mShape.mNode
            mShape.overrideEnabled = 0
            ATTR.connect("{0}.proxyLock".format(_short),"{0}.overrideDisplayTypes".format(str_shape) )
            ATTR.connect("{0}.proxyLock".format(_short),"{0}.overrideDisplayType".format(str_shape) )
        
        
#def is_form(self):
#    if self.getMessage('formNull'):
#        return True
#    return False

#=============================================================================================================
#>> Prerig
#=============================================================================================================
def prerig(self):
    #self._factory.puppet_verify()
    _str_func = 'prerig'
    _short = self.p_nameShort
    _baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'baseNames')
    _l_baseNames = ATTR.datList_get(self.mNode, 'baseNames')
    
    _shape = self.getEnumValueString('basicShape')
    _shapeDirection = self.getEnumValueString('shapeDirection')
    
    _side = self.atUtils('get_side')
    _size = DIST.get_bb_size(self.mNode,True,True)
    
    if self.hasAttr('jointRadius'):
        _sizeSub = self.jointRadius * .5
    else:
        _sizeSub = _size * .2                
    
    #Create preRig Null  ==================================================================================
    mPrerigNull = BLOCKUTILS.prerigNull_verify(self)       
    
    self.atUtils('module_verify')
    mHandleFactory =  self.asHandleFactory(self.mNode)

    ml_formHandles = self.msgList_get('formHandles')
    
    _proxyShape = self.getEnumValueString('proxyShape')
    b_shapers = False
    if self.blockProfile in ['snapPoint']:
        log.debug("|{0}| >> snapPoint ...".format(_str_func)+ '-'*60)            
        mMain = self
        crv = CURVES.create_fromName(_shape, size = _size, direction= _shapeDirection )
        mCrv = cgmMeta.validateObjArg(crv,setClass='cgmObject')
        self.connectChildNode(mCrv,'shapeHelper')
        mCrv.doSnapTo(self)
        mCrv.p_parent = mPrerigNull
        BLOCKSHAPES.color(self, mCrv)
        
        
        
    elif _proxyShape == 'shapers':
        log.debug("|{0}| >> Shapers ...".format(_str_func)+ '-'*60)
        mMain = self
        b_shapers = True
        pos_shaperBase = ml_formHandles[0].p_position
    else:
        mMain = ml_formHandles[0]


    mHandleFactory =  self.asHandleFactory(self.mNode)
    

    if self.hasJoint:        
        log.debug("|{0}| >> [{1}]  Has joint| baseSize: {2} | side: {3}".format(_str_func,_short,_size, _side))     
    
        #Joint Helper ==========================================================================================
        mJointHelper = mHandleFactory.addJointHelper('axis3d',baseSize = _sizeSub, loftHelper = False, lockChannels = ['scale'])
        ATTR.set_standardFlags(mJointHelper.mNode, attrs=['sx', 'sy', 'sz'], 
                               lock=False, visible=True,keyable=False)
    
        self.msgList_connect('jointHelpers',[mJointHelper.mNode])
        if b_shapers:
            mJointHelper.p_parent = mPrerigNull
            mJointHelper.p_position = pos_shaperBase
        
    
    #Helpers=====================================================================================
    #self.msgList_connect('prerigHandles',[self.mNode])
    
    if self.addPivot:
        _size_pivot = _size
        _pivotSetup = self.getEnumValueString('addPivot')
        if _pivotSetup in ['simple','wobbleOnly','wobbleAdd','ballRotate']:
            if ml_formHandles:
                _size_pivot = DIST.get_bb_size(ml_formHandles[0].mNode,True,True)
                """
                mLoft = ml_formHandles[0].getMessageAsMeta('loftCurve')
                if mLoft:
                    _base = DIST.get_axisSize(mLoft.mNode)
                    _size_pivot = MATH.average(_base[0],_base[1])"""
                    
            
            _kws = {"baseShape":'square'}
            
            if _pivotSetup == 'wobbleOnly':
                _kws['baseShape'] = 'squircle'
                _kws['l_pivots'] = ['pivotFront','pivotCenter']
            elif _pivotSetup == 'ballRotate':
                _kws['baseShape'] = 'squircle'
                _kws['l_pivots'] = ['pivotCenter']

            mPivot = BLOCKSHAPES.pivotHelper(self,self,baseSize=_size_pivot,loft=False, mParent = mPrerigNull, **_kws)
            mPivot.p_parent = mPrerigNull
            mDriverGroup = ml_formHandles[0].doCreateAt(setClass=True)
            mDriverGroup.rename("Pivot_driver_grp")
            mDriverGroup.p_parent = mPrerigNull
            mGroup = mPivot.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
            mGroup.p_parent = mDriverGroup
            mc.scaleConstraint([ml_formHandles[0].mNode],mDriverGroup.mNode, maintainOffset = True)
 
            #mHandleFactory.addPivotSetupHelper()
            self.connectChildNode(mPivot,'pivotHelper')

            if _shape in ['pyramid','semiSphere','circle','square']:
                mPivot.p_position = self.p_position
            elif b_shapers:mPivot.p_position = pos_shaperBase
            
            if _pivotSetup in ['wobbleOnly','wobbleAdd','ballRotate']:
                #...Make Pivot point
                #...Make Tilt shape
                
                crv = CURVES.create_fromName('arrowsOnBall', direction = 'y+', size = _size_pivot * 2.0)
                mTilt = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
                
                BLOCKSHAPES.color(self, mTilt,controlType='sub')
                
                mTilt.scale = 2,2,2
                
                mTilt.doSnapTo(ml_formHandles[-1])
                mTilt.p_parent = mPrerigNull
                
                
                mTilt.addAttr('cgmName','tilt')
                mTilt.addAttr('cgmType','pivotHelper')            
                mTilt.doName()
                
                mPivot.connectChildNode(mTilt,'pivotTilt')
                self.msgList_append('prerigHandles',mTilt)
                
                #...Make Spin shape
                mSpin = mHandleFactory.buildBaseShape('arrowRotate180_smallest')
                BLOCKSHAPES.color(self, mSpin,controlType='sub')
                
                mTilt.p_parent = mPivot
                mTilt.resetAttrs()
                
                mSpin.rx = 90
                mSpin.rz = 90
                mSpin.scale = _size_pivot,_size_pivot,_size_pivot
                mSpin.p_parent = mPrerigNull
                
                mSpin.addAttr('cgmName','spin')
                mSpin.addAttr('cgmType','pivotHelper')            
                mSpin.doName()                       
                
                mPivot.connectChildNode(mSpin,'pivotSpin')
                self.msgList_append('prerigHandles',mSpin)

                if _pivotSetup == 'ballRotate':
                    mSpin.p_parent = mPivot

                    mBall = mHandleFactory.buildBaseShape('sphere')
                    BLOCKSHAPES.color(self, mBall,controlType='sub')

                    mBall.scale = _size_pivot,_size_pivot,_size_pivot
                    mBall.doSnapTo(ml_formHandles[0])

                    mBall.addAttr('cgmName','ball')
                    mBall.addAttr('cgmType','pivotHelper')            
                    mBall.doName()
                    
                    mBall.p_parent = mPivot
                    mBall.doName()
                    mPivot.connectChildNode(mBall,'pivotBall')
                    self.msgList_append('prerigHandles',mBall)

        else:
            raise ValueError("Unknown pivot setup: {}".format(_pivotSetup))
                
    
    if self.addScalePivot:
        mScalePivot = mHandleFactory.addScalePivotHelper()
        mScalePivot.p_parent = mPrerigNull
        if b_shapers:mScalePivot.p_position = pos_shaperBase
        
        
    if self.addCog:
        mCog = self.asHandleFactory(ml_formHandles[0]).addCogHelper(shapeDirection= self.getEnumValueString('shapeDirection'))
        
        mShape = mCog.shapeHelper
        
        mLoftMesh = self.getMessageAsMeta('prerigLoftMesh')
        if mLoftMesh:
            p_bb = TRANS.bbCenter_get(mLoftMesh.mNode)
            for mObj in mCog,mShape:
                mObj.p_position = p_bb
        
        mShape.p_parent = mPrerigNull
        mCog.p_parent = mPrerigNull
        

        self.UTILS.controller_walkChain(self,[mCog,mShape],'prerig')

        #if b_shapers:mCog.p_position = pos_shaperBase
        
    if b_shapers:
        mc.parentConstraint([ml_formHandles[0].mNode],mPrerigNull.mNode, maintainOffset = True)
        #mc.scaleConstraint([ml_formHandles[0].mNode],mPrerigNull.mNode, maintainOffset = True)
    else:
        mc.parentConstraint([mMain.mNode],mPrerigNull.mNode, maintainOffset = True)
        #mc.scaleConstraint([mMain.mNode],mPrerigNull.mNode, maintainOffset = True)
    
    return




def prerigDelete(self):
    #if self.getMessage('formLoftMesh'):
    #    mFormLoft = self.getMessage('formLoftMesh',asMeta=True)[0]
    #    for s in mFormLoft.getShapes(asMeta=True):
    #        s.overrideDisplayType = 2     
    
    #if self.getMessage('noTransformNull'):
    #    mc.delete(self.getMessage('noTransformNull'))
    #return BLOCKUTILS.prerig_delete(self,formHandles=True)
    return True

#def is_prerig(self):
#    return BLOCKUTILS.is_prerig(self,msgLinks=['moduleTarget','prerigNull'])

"""
def is_prerig(self):
    _str_func = 'is_prerig'
    _l_missing = []
    
    _d_links = {self : ['moduleTarget']}
    
    for plug,l_links in _d_links.iteritems():
        for l in l_links:
            if not plug.getMessage(l):
                _l_missing.append(plug.p_nameBase + '.' + l)
                
    if _l_missing:
        log.info("|{0}| >> Missing...".format(_str_func))  
        for l in _l_missing:
            log.info("|{0}| >> {1}".format(_str_func,l))  
        return False
    return True"""

#=============================================================================================================
#>> rig
#=============================================================================================================
def rigDelete(self):
    
    return
    try:self.moduleTarget.masterControl.delete()
    except Exception as err:
        for a in err:
            print(a)
    return True
            
def is_rig(self):
    try:
        _str_func = 'is_rig'
        _l_missing = []
        
        _d_links = {'moduleTarget' : ['constrainNull']}
        
        for plug,l_links in list(_d_links.items()):
            _mPlug = self.getMessage(plug,asMeta=True)
            if not _mPlug:
                _l_missing.append("{0} : {1}".format(plug,l_links))
                continue
            for l in l_links:
                if not _mPlug[0].getMessage(l):
                    _l_missing.append(plug + '.' + l)
    
        if _l_missing:
            log.info("|{0}| >> Missing...".format(_str_func))  
            for l in _l_missing:
                log.info("|{0}| >> {1}".format(_str_func,l))  
            return False
        return True
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


#=============================================================================================================
#>> Skeleton
#=============================================================================================================
def skeleton_build(self, forceNew = True):
    _short = self.mNode
    _str_func = '[{0}] > skeleton_build'.format(_short)
    log.debug("|{0}| >> ...".format(_str_func)) 
    
    _radius = 1
    ml_joints = []
    
    mModule = self.moduleTarget
    if not mModule:
        raise ValueError("No moduleTarget connected")
    
    mRigNull = mModule.rigNull
    if not mRigNull:
        raise ValueError("No rigNull connected")
    
    if not self.hasJoint:
        return True
    
    #>> If skeletons there, delete ------------------------------------------------------------------------ 
    _bfr = mRigNull.msgList_get('moduleJoints',asMeta=True)
    if _bfr:
        log.debug("|{0}| >> Joints detected...".format(_str_func))            
        if forceNew:
            log.debug("|{0}| >> force new...".format(_str_func))                            
            mc.delete([mObj.mNode for mObj in _bfr])
        else:
            return _bfr
        
    ml_formHandles = self.msgList_get('formHandles')
    
    ml_jointHelpers = self.msgList_get('jointHelpers')
    mJoint = ml_jointHelpers[0].doCreateAt('joint')
    JOINTS.freezeOrientation(mJoint)

    _l_namesToUse = self.atUtils('skeleton_getNameDicts',False, 1)
    for k,v in list(_l_namesToUse[0].items()):
        mJoint.doStore(k,v)
        mJoint.doName()
    mJoint.doName()
    
    #if self.getMayaAttr('cgmName'):
        #self.copyAttrTo('cgmName',mJoint.mNode,'cgmName',driven='target')
    #else:
        #self.copyAttrTo('blockType',mJoint.mNode,'cgmName',driven='target')
        
    #if mModule.getMayaAttr('cgmDirection'):
    #    mModule.copyAttrTo('cgmDirection',mJoint.mNode,'cgmDirection',driven='target')
    #if mModule.getMayaAttr('cgmPosition'):
    #    mModule.copyAttrTo('cgmPosition',mJoint.mNode,'cgmPosition',driven='target')
        
    mJoint.doName()

    mRigNull.msgList_connect('moduleJoints', [mJoint])
    
    self.atBlockUtils('skeleton_connectToParent')
    
    mJoint.rotateOrder = 5
    
    mJoint.displayLocalAxis = 1
    #Measured from the shaped geo, picking the shape in the same order rig_controls does
    mShapeHelper = self.getMessageAsMeta('shapeHelper')
    if mShapeHelper:
        _radius = self.atUtils('jointRadius_fromShape', mShapeHelper)
    elif self.getEnumValueString('proxyShape') == 'shapers':
        _radius = self.atUtils('jointRadius_fromFormSections')
    else:
        _radius = self.atUtils('jointRadius_fromShape', ml_formHandles[0] if ml_formHandles else None)
        
    if _radius is None:
        _radius = self.atUtils('get_shapeOffset')
        log.warning("|{0}| >> shape not measured | using shapeOffset: {1}".format(_str_func,_radius))
    mJoint.radius = _radius
    
    return mJoint.mNode        

        
def skeleton_check(self):
    if self.getMessage('moduleTarget'):
        if self.moduleTarget.getMessage('rigNull'):
            if not self.hasJoint:
                return True            
            if self.moduleTarget.rigNull.msgList_get('moduleJoints'):
                return True
    return False

def skeletonDelete(self):
    if is_skeletonized(self):
        log.warning("MUST ACCOUNT FOR CHILD JOINTS")
        mc.delete(self.getMessage('rootJoint'))
    return True
            

#=============================================================================================================
#>> rig
#=============================================================================================================
#NOTE - self here is a rig Factory....

d_preferredAngles = {'head':[0,-10, 10]}#In terms of aim up out for orientation relative values, stored left, if right, it will invert
d_rotateOrders = {'head':'yxz'}

#Rig build stuff goes through the rig build factory ------------------------------------------------------
def rig_prechecks(self):
    _str_func = 'rig_prechecks'
    log.debug(cgmGEN.logString_start(_str_func))
    
    mBlock = self.mBlock
    
    if not mBlock.dynParentModeEnabled and not mBlock.parentToDriver:
        self.l_precheckErrors.append("If dynParentModeEnabled is False, parentToDriver must be True")
    

@cgmGEN.Timer
def rig_dataBuffer(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_dataBuffer'
        log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
        log.debug(self)
        
        mBlock = self.mBlock
        mModule = self.mModule
        mRigNull = self.mRigNull
        mPrerigNull = mBlock.prerigNull
        ml_formHandles = mBlock.msgList_get('formHandles')
        if not ml_formHandles:
            mJointHelper = mBlock.getMessageAsMeta('jointHelper')
            if mJointHelper:
                ml_formHandles = [mJointHelper]
            else:
                ml_formHandles = mBlock
                
        self.ml_formHandles=ml_formHandles
        ml_prerigHandles = mBlock.msgList_get('prerigHandles')
        
        ml_handleJoints = mPrerigNull.msgList_get('handleJoints')
        mMasterNull = self.d_module['mMasterNull']
        
        try:self.mRootFormHandle = ml_formHandles[0]
        except:self.mRootFormHandle = self
        
        log.debug(cgmGEN._str_subLine)
        
        for k in ['addPivot','mirrorSetup','addAim','pivotDriverSetup']:
            self.__dict__['str_{0}'.format(k)] = ATTR.get_enumValueString(mBlock.mNode,k)        
        
        #Offset ============================================================================    
        self.v_offset = self.mPuppet.atUtils('get_shapeOffset') * mBlock.controlOffsetMult

        log.debug("|{0}| >> self.v_offset: {1}".format(_str_func,self.v_offset))    
        
        self.d_blockNameDict = mBlock.atUtils('get_baseNameDict')

        self.b_scaleSetup = mBlock.scaleSetup
        
        #DynParents =============================================================================
        self.UTILS.get_dynParentTargetsDat(self)
        
        #Settings Parent
        self.mSettingsParent = None
        if mBlock.blockProfile in ['snapPoint'] or mBlock.parentVisAttr:
            mModuleParent =  self.d_module['mModuleParent']
            if mModuleParent:
                mSettings = mModuleParent.rigNull.settings
            else:
                log.debug("|{0}| >>  using puppet...".format(_str_func))
                mSettings = self.d_module['mMasterControl'].controlVis
            
            self.mSettingsParent = mSettings
        
        #Mirror handle setup ======================================================================
        self.b_mirrorSetup = False
        if self.str_mirrorSetup == 'auto':
            if self.d_module['mirrorDirection'] in ['Left','left']:
                self.b_mirrorSetup = True
        elif self.str_mirrorSetup == 'on':
            self.b_mirrorSetup = True
            
            
        #rotateOrder =============================================================================
        _str_orientation = self.d_orientation['str']
        
        self.rotateOrder = "{0}{1}{2}".format(_str_orientation[1],_str_orientation[2],_str_orientation[0])
        self.rotateOrderIK = "{2}{0}{1}".format(_str_orientation[0],_str_orientation[1],_str_orientation[2])
        
        log.debug("|{0}| >> rotateOrder | self.rotateOrder: {1}".format(_str_func,self.rotateOrder))
        log.debug("|{0}| >> rotateOrder | self.rotateOrderIK: {1}".format(_str_func,self.rotateOrderIK))
    
        log.debug(cgmGEN._str_subLine)

        log.debug(cgmGEN._str_subLine)    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


def rig_skeleton(self):
    _short = self.d_block['shortName']
    
    _str_func = '[{0}] > rig_skeleton'.format(_short)
    log.info("|{0}| >> ...".format(_str_func))  
    _start = time.time()
        
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    ml_jointsToConnect = []
    ml_jointsToHide = []
    ml_joints = mRigNull.msgList_get('moduleJoints')

    self.d_joints['ml_moduleJoints'] = ml_joints
    BLOCKUTILS.skeleton_pushSettings(ml_joints,
                                     self.d_orientation['str'],
                                     self.d_module['mirrorDirection'],
                                     d_rotateOrders, d_preferredAngles)
    
    for mJnt in ml_joints:
        mJnt.segmentScaleCompensate = 0
        
    ml_rigJoints = BLOCKUTILS.skeleton_buildDuplicateChain(self,ml_joints, 'rig', self.mRigNull,'rigJoints')
    
    if self.mBlock.addAim:
        log.info("|{0}| >> Aim...".format(_str_func))              
        ml_aimFKJoints = BLOCKUTILS.skeleton_buildDuplicateChain(self,ml_joints[-1], 'aimFK', self.mRigNull, 'aimFKJoint', singleMode = True )
        ml_aimBlendJoints = BLOCKUTILS.skeleton_buildDuplicateChain(self,ml_joints[-1], 'blend', self.mRigNull, 'aimBlendJoint', singleMode = True)
        ml_aimIkJoints = BLOCKUTILS.skeleton_buildDuplicateChain(self,ml_joints[-1], 'aim', self.mRigNull, 'aimIKJoint', singleMode = True)
        ml_jointsToConnect.extend(ml_aimFKJoints + ml_aimIkJoints)
        ml_jointsToHide.extend(ml_aimBlendJoints)
        
    """
    #Mirror if side...
    if self.d_module['mirrorDirection'] in ['Left','left']:
        log.debug("|{0}| >> Mirror direction ...".format(_str_func))
        ml_fkAttachJoints = BUILDUTILS.joints_mirrorChainAndConnect(self, ml_joints)
        ml_jointsToHide.extend(ml_fkAttachJoints)#...make sure to do this to other modules. settings get hidden on left side modules otherwise    
        #ATTR.set(mJoint.mNode,"r{0}".format(self.d_orientation['str'][2]),180)
    """
    #...joint hide -----------------------------------------------------------------------------------
    for mJnt in ml_jointsToHide:
        try:
            mJnt.drawStyle =2
        except:
            mJnt.radius = .00001
            
    #...connect... 
    self.fnc_connect_toRigGutsVis( ml_jointsToConnect )
    
    BUILDERUTILS.joints_connectToParent(self)
    log.info("|{0}| >> Time >> = {1} seconds".format(_str_func, "%0.3f"%(time.time()-_start)))
    return

def rig_shapes(self):
    _short = self.d_block['shortName']
    _str_func = '[{0}] > rig_shapes'.format(_short)
    log.info("|{0}| >> ...".format(_str_func))  
    _start = time.time()
    
    mBlock = self.mBlock
    ml_formHandles = self.ml_formHandles
    mMainHandle = ml_formHandles[0]
    ml_jointHelpers = mBlock.msgList_get('jointHelpers')
    mHelper = ml_jointHelpers[0]
    mRigNull = self.mRigNull
    
    #Get our base size from the block
    _size = DIST.get_bb_size(mMainHandle.mNode,True,True)
    _side = BLOCKUTILS.get_side(self.mBlock)
    #_ikPos = mHelper.getPositionByAxisDistance(mBlock.getEnumValueString('axisAim'), _size *2)
    _short_module = self.mModule.mNode
    ml_joints = self.d_joints['ml_moduleJoints']
    mBlock_upVector = mBlock.getAxisVector('y+')
    _offset = self.v_offset
    
    #pprint.pprint(vars())
    

    #Control ----------------------------------------------------------------------------------
    log.info("|{0}| >> Main control shape...".format(_str_func))
    _str_rotPivot = mBlock.getEnumValueString('rotPivotPlace')
    
    if _str_rotPivot == 'cog' and mBlock.addCog and mBlock.getMessage('cogHelper'):
        log.info("|{0}| >> Cog pivot setup... ".format(_str_func))
        mControl = mBlock.cogHelper.doCreateAt()
    elif _str_rotPivot == 'jointHelper':
        mControl = mHelper.doCreateAt()        
    else:
        mControl = mMainHandle.doCreateAt()
        
    #Mirror if side...
    if self.b_mirrorSetup:
        mTmpGrp = mControl.doCreateAt()
        mControl.p_parent = mTmpGrp
        log.debug("|{0}| >> Mirror direction ...".format(_str_func))
        ATTR.set(mControl.mNode,"r{0}".format(self.d_orientation['str'][2]),180)
        mControl.p_parent = False
        mTmpGrp.delete()
        
    if mBlock.addScalePivot and mBlock.getMessage('scalePivotHelper'):
        log.info("|{0}| >> Scale Pivot setup...".format(_str_func))
        TRANS.scalePivot_set(mControl.mNode, mBlock.scalePivotHelper.p_position)
        
        
    if mBlock.addCog and mBlock.getMessage('cogHelper'):
        log.info("|{0}| >> Cog helper setup... ".format(_str_func))
        mCog = RIGSHAPES.rootOrCog(self)#mBlock.cogHelper.doCreateAt()
        #ATTR.break_connection(mCog.mNode,'visibility')
        """
        mCogHelper = mBlock.cogHelper
        mCog = mCogHelper.doCreateAt(setClass=True)        
        CORERIG.shapeParent_in_place(mCog.mNode,mBlock.cogHelper.shapeHelper.mNode,True)

        mRigNull.connectChildNode(mCog,'rigRoot','rigNull')#Connect    
        CORERIG.colorControl(mCog.mNode,_side,'sub')
        mCog.doStore('cgmName','{0}_cog'.format(self.d_module['partName']))
        mCog.doStore('cgmAlias','cog')
        mCog.doName()"""
        mCog.p_parent = False
        
    
        
    #Shape -------------------------------------------------------------------------------------
    mShapeHelper = mBlock.getMessageAsMeta('shapeHelper')
    if mShapeHelper:
        CORERIG.shapeParent_in_place(mControl,mShapeHelper.mNode,True)
        
    elif mBlock.getEnumValueString('proxyShape') == 'shapers' or (
            mBlock.getEnumValueString('proxyShape') == 'geoOnly' and
            (mBlock.getMessage('prerigLoftMesh') or [mG for mG in (mBlock.msgList_get('proxyMeshGeo') or []) if mG.getMayaType() == 'nurbsSurface'])):
        #geoOnly cube-form blocks (and duplicates whose default piece was deleted) have no cast surface: they fall through to the main handle shape
        ml_fkShapes = self.atBuilderUtils('shapes_fromCast',
                                          offset = _offset,
                                          mode = 'singleCurve')#limbHandle
        CORERIG.shapeParent_in_place(mControl,ml_fkShapes[0].mNode,False)
        
        
    else:
        CORERIG.shapeParent_in_place(mControl,mMainHandle.mNode,True)

    mControl = cgmMeta.validateObjArg(mControl,'cgmObject',setClass=True)
    
    
    for a,v in list(self.d_blockNameDict.items()):
        mControl.doStore(a,v)
    mControl.doName()    
    
    CORERIG.colorControl(mControl.mNode,_side,'main')
    
    mRigNull.connectChildNode(mControl,'handle','rigNull')#Connect
    mRigNull.connectChildNode(mControl,'settings','rigNull')#Connect    
    
    #Aim=============================================================================================
    if mBlock.addAim:
        log.info("|{0}| >> Aim setup...".format(_str_func))  
        #_vec_aim = MATH.get_obj_vector(mBlock.vectorAimHelper.mNode,asEuclid=True)    
        #_ikPos = DIST.get_pos_by_vec_dist(mControl.p_position, _vec_aim, mBlock.baseSize[2])
        
        #_dist = DIST.get_distance_between_points(mBlock.defineAimHelper.p_position, mControl.p_position)
        #_ikPos = mControl.getPositionByAxisDistance(mBlock.getEnumValueString('axisAim'), _dist)
        _ikPos = mBlock.defineAimHelper.p_position
        _size_aim = TRANS.bbSize_get(mBlock.defineAimHelper.mNode, mode = 'max')
        ikCurve = CURVES.create_fromName('sphere2',_size_aim)
        textCrv = CURVES.create_text(mBlock.getAttr('cgmName') or mBlock.blockType,_size_aim/2)
        CORERIG.shapeParent_in_place(ikCurve,textCrv,False)
        
        mLookAt = cgmMeta.validateObjArg(ikCurve,'cgmObject',setClass=True)
        mLookAt.p_position = _ikPos
        
        SNAP.aim_atPoint(mLookAt.mNode, mHelper.p_position, 'z-', mode='vector', vectorUp = mBlock_upVector)
        
        ATTR.copy_to(_short_module,'cgmName',mLookAt.mNode,driven='target')
        #mIK.doStore('cgmName','head')
        
        for a,v in list(self.d_blockNameDict.items()):
            mLookAt.doStore(a,v)
            
        mLookAt.doStore('cgmTypeModifier','lookAt')
        mLookAt.doName()
        
        CORERIG.colorControl(mLookAt.mNode,_side,'main')
        mRigNull.connectChildNode(mLookAt,'lookAtHandle','rigNull')#Connect
        
        
    
    
    #Direct Controls =============================================================================
    log.info("|{0}| >> Direct controls...".format(_str_func))      
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    
    if len(ml_rigJoints) < 3:
        d_direct = {'size':_size/3}
    else:
        d_direct = {'size':None}
        
    ml_directShapes = self.atBuilderUtils('shapes_fromCast',
                                          ml_rigJoints,
                                          mode ='direct',**d_direct)
                                                                                                                                                            #offset = 3

    for i,mCrv in enumerate(ml_directShapes):
        CORERIG.colorControl(mCrv.mNode,_side,'sub')
        CORERIG.shapeParent_in_place(ml_rigJoints[i].mNode,mCrv.mNode, False, replaceShapes=True)
        for mShape in ml_rigJoints[i].getShapes(asMeta=True):
            mShape.doName()

    for mJnt in ml_rigJoints:
        try:
            mJnt.drawStyle =2
        except:
            mJnt.radius = .00001
            
    #Pivots =======================================================================================
    if mBlock.getMessage('pivotHelper'):

        if self.str_addPivot == 'wobbleOnly':
            #_l = ['center','front','spin','tilt']
            _l = ['spin','tilt','center']
            RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l, mode = self.str_addPivot)
        elif self.str_addPivot == 'wobbleAdd':
            _l  = ['center','back','front','left','right','spin','tilt']
            RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l, mode = self.str_addPivot)            
        elif self.str_addPivot == 'ballRotate':
            _l  = ['spin','tilt']
            RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l, mode = self.str_addPivot)  
        else:
            RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, mode = self.str_addPivot)
        
        #mBlock.atBlockUtils('pivots_buildShapes', mMainHandle.pivotHelper, mRigNull)


    log.info("|{0}| >> Time >> = {1} seconds".format(_str_func, "%0.3f"%(time.time()-_start)))
    
def rig_controls(self):
    try:
        _short = self.d_block['shortName']
        _str_func = '[{0}] > rig_controls'.format(_short)
        log.info("|{0}| >> ...".format(_str_func))  
        _start = time.time()
      
        mBlock = self.mBlock
        ml_formHandles = mBlock.msgList_get('formHandles')
        mMainHandle = self.mRootFormHandle#ml_formHandles[0]    
        mRigNull = self.mRigNull
        ml_controlsAll = []#we'll append to this list and connect them all at the end
        mRootParent = self.mDeformNull
        mSettings = mRigNull.settings
        
            
        mHandle = mRigNull.handle
        
        # Drivers ==============================================================================================    
        #>> vis Drivers ================================================================================================	
        mPlug_visSub = self.atBuilderUtils('build_visModuleMD','visSub')
        mPlug_visDirect = self.atBuilderUtils('build_visModuleMD','visDirect')
        self.atBuilderUtils('build_visModuleProxy')#...proxyVis wiring

        # Connect to visModule ...
        ATTR.connect(self.mPlug_visModule.p_combinedShortName, 
                     "{0}.visibility".format(self.mDeformNull.mNode))        
        
        

        
        if self.mBlock.addAim:        
            mPlug_aim = cgmMeta.cgmAttr(mSettings.mNode,'blend_aim',attrType='float',minValue=0,maxValue=1,lock=False,keyable=True)
            
        #Cog ========================================================================================
        log.debug("|{0}| >> Root...".format(_str_func))

        
        mRoot = mRigNull.getMessageAsMeta('rigRoot')
        if mRoot:
            log.debug("|{0}| >> Found rigRoot : {1}".format(_str_func, mRoot))
            
            
            _d = MODULECONTROL.register(mRoot,
                                        addDynParentGroup = self.mBlock.dynParentModeEnabled,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = True)
            
            mRoot = _d['mObj']
            mRoot.masterGroup.parent = mRootParent
            mRootParent = mRoot#Change parent going forward...
            ml_controlsAll.append(mRoot)        
        
        #mHandle ========================================================================================
        log.info("|{0}| >> Found handle : {1}".format(_str_func, mHandle))
        d_space = {'addDynParentGroup':True}
        if mBlock.numSpacePivots:
            d_space['addSpacePivots'] = mBlock.numSpacePivots
        
        if mBlock.getMessage('blockMirror') or self.b_mirrorSetup:
            _mirrorAxis = "translateX,translateY,translateZ"
        else:
            _mirrorAxis="translateX,rotateY,rotateZ"
            

        
        
        _d = MODULECONTROL.register(mHandle,
                                    addConstraintGroup=False,
                                    addSDKGroup = mBlock.buildSDK,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis=_mirrorAxis,
                                    makeAimable = True,**d_space)
        
        mHandle = _d['mObj']
        mHandle.masterGroup.parent = mRootParent
        ml_controlsAll.append(mHandle)            
        
        #>> settings ========================================================================================
        if mSettings.mNode != mHandle.mNode:
            log.info("|{0}| >> Settings setup : {1}".format(_str_func, mSettings))        
            MODULECONTROL.register(mSettings)
            mSettings.masterGroup.parent = mHandle
            ml_controlsAll.append(mSettings)
            
            
        #Settings Parent ==================================================================================
        if self.mSettingsParent or mBlock.parentVisAttr:
            if mBlock.parentVisAttr:
                str_attr = "show_{0}".format(self.d_module['partName'])                
            else:
                str_attr = "snapPoint_{0}".format(self.d_module['partName'])

            #Build the network
            self.mSettingsParent.addAttr(str_attr,enumName = 'off:lock:on',
                                         defaultValue = 2, value = 0,
                                         attrType = 'enum',keyable = False,
                                         hidden = False)
            str_objName = mHandle.mNode
            str_driver = self.mSettingsParent.mNode
            mHandle.overrideEnabled = 1
            d_ret = NODEFACTORY.argsToNodes("%s.overrideVisibility = if %s.%s > 0"%(str_objName,str_driver,str_attr)).doBuild()
            log.debug(d_ret)
            d_ret = NODEFACTORY.argsToNodes("%s.overrideDisplayType = if %s.%s == 2:0 else 2"%(str_objName,str_driver,str_attr)).doBuild()
            
            for shape in mc.listRelatives(mHandle.mNode,shapes=True,fullPath=True):
                log.debug(shape)
                mc.connectAttr("%s.overrideVisibility"%str_objName,"%s.overrideVisibility"%shape,force=True)
                mc.connectAttr("%s.overrideDisplayType"%str_objName,"%s.overrideDisplayType"%shape,force=True)            
            
    
        #>> Direct Controls ================================================================================
        ml_rigJoints = self.mRigNull.msgList_get('rigJoints')
        ml_controlsAll.extend(ml_rigJoints)
        
        for i,mObj in enumerate(ml_rigJoints):
            d_buffer = MODULECONTROL.register(mObj,
                                              typeModifier='direct',
                                              addDynParentGroup = True,                                          
                                              mirrorSide= self.d_module['mirrorDirection'],
                                              mirrorAxis="translateX,rotateY,rotateZ",
                                              makeAimable = False)
    
            mObj = d_buffer['instance']
            ATTR.set_hidden(mObj.mNode,'radius',True)        
            if mObj.hasAttr('cgmIterator'):
                ATTR.set_hidden(mObj.mNode,'cgmIterator',True)        
                
            for mShape in mObj.getShapes(asMeta=True):
                ATTR.connect(mPlug_visDirect.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
    
    
        # Pivots =================================================================================================
        if mBlock.getMessage('pivotHelper'):
            log.info("|{0}| >> Pivot helper found".format(_str_func))
            if self.str_addPivot == 'wobbleOnly':
                l_order = ['spin','tilt','center']
            elif self.str_addPivot == 'wobbleAdd':
                l_order  = ['center','back','front','left','right','spin','tilt']
            elif self.str_addPivot == 'ballRotate':
                l_order  = ['spin','tilt']
            else:
                l_order = ['center','front','back','left','right']
                
                
            for a in l_order:#This order matters------------------------------------------------------------------
                str_a = 'pivot' + a.capitalize()
                if mRigNull.getMessage(str_a):
                    log.info("|{0}| >> Found: {1}".format(_str_func,str_a))
                    
                    mPivot = mRigNull.getMessage(str_a,asMeta=True)[0]
                    
                    d_buffer = MODULECONTROL.register(mPivot,
                                                      typeModifier='pivot',
                                                      mirrorSide= self.d_module['mirrorDirection'],
                                                      mirrorAxis="translateX,rotateY,rotateZ",
                                                      makeAimable = False)
                    
                    mPivot = d_buffer['instance']
                    ml_controlsAll.append(mPivot)
                    
                    if self.str_addPivot not in ['wobbleOnly']:
                        if self.str_addPivot == 'wobbleAdd' and a in ['spin','tilt']:
                            continue
                        for mShape in mPivot.getShapes(asMeta=True):
                            ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))                
                    
                    
            
        
        #>> headLookAt ========================================================================================
        if mRigNull.getMessage('lookAtHandle'):
            mLookAtHandle = mRigNull.lookAtHandle
            log.info("|{0}| >> Found lookAtHandle : {1}".format(_str_func, mLookAtHandle))
            MODULECONTROL.register(mLookAtHandle,
                                   typeModifier='lookAt',
                                   addSpacePivots = 1,
                                   addDynParentGroup = True,
                                   addConstraintGroup=False,
                                   mirrorSide= self.d_module['mirrorDirection'],
                                   mirrorAxis="translateX,rotateY,rotateZ",
                                   makeAimable = False)
            mLookAtHandle.masterGroup.parent = mRootParent
            ml_controlsAll.append(mLookAtHandle)
    
        mHandleFactory = mBlock.asHandleFactory()
        for mCtrl in ml_controlsAll:            
            if mCtrl.hasAttr('radius'):
                ATTR.set(mCtrl.mNode,'radius',0)        
            
            ml_pivots = mCtrl.msgList_get('spacePivots')
            if ml_pivots:
                log.debug("|{0}| >> Coloring spacePivots for: {1}".format(_str_func,mCtrl))
                for mPivot in ml_pivots:
                    mHandleFactory.color(mPivot.mNode, controlType = 'sub')            
                    ml_controlsAll.append(mPivot)    
                    mPivot.constraintGroup.p_parent = self.d_module['mMasterNull'].spacePivotsGroup
    
    
            for mShape in mCtrl.getShapes(asMeta=True):
                if not ATTR.get_driver(mShape.mNode,'overrideVisibility'):
                    ATTR.connect(self.mPlug_visModule.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
                        
        #Connections =======================================================================================
        #ml_controlsAll = self.atBuilderUtils('register_mirrorIndices', ml_controlsAll)
        mRigNull.msgList_connect('controlsAll',ml_controlsAll)
        mRigNull.moduleSet.extend(ml_controlsAll)
        
        log.info("|{0}| >> Time >> = {1} seconds".format(_str_func, "%0.3f"%(time.time()-_start)))                
        
        
        
        return 
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err)

def rig_frame(self):
    try:
        _short = self.d_block['shortName']
        _str_func = '[{0}] > rig_rigFrame'.format(_short)
        log.info("|{0}| >> ...".format(_str_func))  
        _start = time.time()
        
        mBlock = self.mBlock
        ml_formHandles = mBlock.msgList_get('formHandles')
        mMainHandle = self.mRootFormHandle#ml_formHandles[0]    
        mRigNull = self.mRigNull
        mHandle = mRigNull.handle        
        log.info("|{0}| >> Found mHandle : {1}".format(_str_func, mHandle))
        
        #Changing targets - these change based on how the setup rolls through
        mDirectDriver = mHandle
        mAimDriver = mHandle
        mRootParent = self.mDeformNull
        
        if mBlock.parentToDriver:
            #This was causing issues with toe setup , need to resolve...
            log.debug("|{0}| >> Parent to driver".format(_str_func))
            #raise ValueError,"This was causing issues with toe setup , need to resolve..."
            self.mDeformNull.p_parent = self.md_dynTargetsParent['attachDriver'].mNode        
        
        #Pivot Setup ========================================================================================
        if mBlock.getMessage('pivotHelper'):
            log.info("|{0}| >> Pivot setup...".format(_str_func))
            
            mPivotResultDriver = mHandle.doCreateAt()
            _part = self.d_module['partName']
            mPivotResultDriver.addAttr('cgmName','{0}_pivotResult'.format(_part))
            mPivotResultDriver.addAttr('cgmType','driver')
            mPivotResultDriver.doName()
            
            mPivotResultDriver.addAttr('cgmAlias', '{0}_PivotResult'.format(_part))
            
            mDirectDriver = mPivotResultDriver
            mAimDriver = mPivotResultDriver
            mRigNull.connectChildNode(mPivotResultDriver,'pivotResultDriver','rigNull')#Connect    
            
            
            _pivot_kws = {}
            pivotSetup = 'default'
            if self.str_addPivot == 'wobbleOnly':
                _pivot_kws['l_pivotOrder'] = ['spin','tilt','center']
                pivotSetup = 'wobble'
                _pivot_kws['setupWobble'] = True 
            elif self.str_addPivot == 'wobbleAdd':
                _pivot_kws['l_pivotOrder']  = ['center','back','front','left','right','spin','tilt']                
                _pivot_kws['setupWobble'] = True 
                _pivot_kws['setupSpin'] = False
            elif self.str_addPivot == 'ballRotate':
                _pivot_kws['l_pivotOrder'] = ['spin','tilt']
                pivotSetup = 'ballRotate'

            
            if self.str_pivotDriverSetup == 'dynParent':
                _pivot_kws['mDag'] = self.mDeformNull
                mDriverPoint =self.mModule.atUtils('get_driverPoint',None)
                mc.parentConstraint(mDriverPoint.mNode,
                                    self.mDeformNull.mNode, maintainOffset = True)

            mBlock.atBlockUtils('pivots_setup', mControl = mHandle, mRigNull = mRigNull, pivotResult = mPivotResultDriver, rollSetup = 'default',
                                front = 'front', back = 'back', setup= pivotSetup, **_pivot_kws)#front, back to clear the toe, heel defaults
            
    
        #Aim ========================================================================================
        if mBlock.addAim:
            log.info("|{0}| >> Aim setup...".format(_str_func))
            
            mSettings = mRigNull.settings
            
            mPlug_aim = cgmMeta.cgmAttr(mSettings.mNode,'blend_aim',attrType='float',lock=False,keyable=True)
            
            mAimFKJoint = mRigNull.getMessage('aimFKJoint', asMeta=True)[0]
            mAimIKJoint = mRigNull.getMessage('aimIKJoint', asMeta=True)[0]
            mAimBlendJoint = mRigNull.getMessage('aimBlendJoint', asMeta=True)[0]

            mAimLookAt = mRigNull.lookAtHandle
            
            ATTR.connect(mPlug_aim.p_combinedShortName, "{0}.v".format(mAimLookAt.mNode))
            
            #Setup Aim -------------------------------------------------------------------------------------
            if mBlock.addAim == 1:
                mc.aimConstraint(mAimLookAt.mNode,
                                 mAimIKJoint.mNode,
                                 maintainOffset = True, weight = 1,
                                 aimVector = self.d_orientation['vectorAim'],
                                 upVector = self.d_orientation['vectorUp'],
                                 worldUpVector = self.d_orientation['vectorUp'],
                                 worldUpObject = mAimDriver.mNode,
                                 worldUpType = 'objectRotation' )
            else:
                mc.aimConstraint(mAimLookAt.mNode,
                                 mAimIKJoint.mNode,
                                 maintainOffset = True, weight = 1,
                                 aimVector = self.d_orientation['vectorAim'],
                                 upVector = self.d_orientation['vectorUp'],
                                 worldUpVector = self.d_orientation['vectorUp'],
                                 worldUpObject = mAimLookAt.mNode,
                                 worldUpType = 'objectRotation' )                
    
            #Setup blend ----------------------------------------------------------------------------------
            RIGCONSTRAINT.blendChainsBy(mAimFKJoint,mAimIKJoint,mAimBlendJoint,
                                        driver = mPlug_aim.p_combinedName,l_constraints=['orient'])
            
            #Parent pass ---------------------------------------------------------------------------------
            if mBlock.addAim == 1:
                mDirectDriver = mAimBlendJoint                        
            
                mAimLookAt.masterGroup.parent = mAimDriver
            
                for mObj in mAimFKJoint,mAimIKJoint,mAimBlendJoint:
                    mObj.parent = mAimDriver
            else:#Handle
                mAimLookAt.masterGroup.parent = mRootParent
                                
                for mObj in mAimFKJoint,mAimIKJoint,mAimBlendJoint:
                    mObj.parent = mHandle.p_parent
                    
                mAimGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'aim',setClass='cgmObject')
                mAimGroup.p_parent = mAimBlendJoint
                
    
        else:
            log.info("|{0}| >> NO aim setup...".format(_str_func))    
            
    
        #Direct  ===================================================================================
        ml_rigJoints = mRigNull.msgList_get('rigJoints')

        if self.str_pivotDriverSetup == 'default':
            mParentForDirect = mDirectDriver
        else:
            mParentForDirect = mHandle
        
        #Parent the direct control to the 
        if ml_rigJoints[0].getMessage('masterGroup'):
            ml_rigJoints[0].masterGroup.parent = mParentForDirect
        else:
            ml_rigJoints[0].parent = mParentForDirect
            
        log.info("|{0}| >> Time >> = {1} seconds".format(_str_func, "%0.3f"%(time.time()-_start)))
    except Exception as err:
        cgmGEN.cgmExceptCB(Exception,err,msg=vars())
    
def rig_cleanUp(self):
    _short = self.d_block['shortName']
    _str_func = '[{0}] > rig_cleanUp'.format(_short)
    log.info("|{0}| >> ...".format(_str_func))  
    _start = time.time()
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mHandle = mRigNull.handle            
    mSettings = mRigNull.settings
    
    
    mMasterControl= self.d_module['mMasterControl']
    mMasterDeformGroup= self.d_module['mMasterDeformGroup']    
    mMasterNull = self.d_module['mMasterNull']
    mModuleParent = self.d_module['mModuleParent']
    mPlug_globalScale = self.d_module['mPlug_globalScale']
    
    
    #>>  Parent and constraining joints and rig parts =======================================================
    #>>>> mSettings.masterGroup.parent = mHandle
    
    #>>  DynParentGroups - Register parents for various controls ============================================
    #>>  DynParentGroups - Register parents for various controls ============================================
    if self.mBlock.dynParentModeEnabled:
        ml_baseDynParents = []
        ml_endDynParents = self.ml_dynParentsAbove + self.ml_dynEndParents# + [mRoot]
        ml_ikDynParents = []
        
        if self.str_pivotDriverSetup == 'dynParent':
            mDriver = mRigNull.getMessage('pivotResultDriver',asMeta=True)
            if mDriver:
                ml_baseDynParents.insert(0, mDriver)
                if not mDriver[0].hasAttr('cgmAlias'):
                    mDriver.addAttr('cgmAlias','pivotDriver')

        #...Handle -----------------------------------------------------------------------------------   
        ml_targetDynParents = copy.copy(ml_baseDynParents)
        ml_targetDynParents.append(self.md_dynTargetsParent['attachDriver'])
        ml_targetDynParents.extend(ml_endDynParents)
        
        ml_targetDynParents.append(self.md_dynTargetsParent['world'])
        
        mRoot = mRigNull.getMessageAsMeta('rigRoot')
        if mRoot:
            mRootDynGroup = mRoot.getMessageAsMeta('dynParentGroup')
            mRootDynGroup.dynMode = mBlock.dynParentMode
            mRootDynGroup.scaleMode = mBlock.dynParentScaleMode
            for o in ml_targetDynParents:
                mRootDynGroup.addDynParent(o)
            mRootDynGroup.rebuild()
            if self.b_scaleSetup:
                BUILDERUTILS.scaleSetup_dynParentDefaultIndex(
                    self, mRoot, mRootDynGroup, mBlock=mBlock, ml_targetDynParents=ml_targetDynParents)
            BUILDERUTILS.scaleSetup_scaleSpacePuppetDefault(
                self, mRoot, mBlock, scaleModeAttr='dynParentScaleMode')
            
            ml_targetDynParents.insert(0,mRoot)
            if self.b_scaleSetup:
                ml_baseDynParents.append(mRoot)
        
        #...don't add space pivots till here    
        ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
        
        if self.b_scaleSetup:
            ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
        
        #Add our parents
        mDynGroup = mHandle.getMessageAsMeta('dynParentGroup')
        if mDynGroup:
            log.info("|{0}| >> dynParentSetup : {1}".format(_str_func,mDynGroup))  
            
            
            mDynGroup.dynMode = mBlock.dynParentMode#0
            mDynGroup.scaleMode = mBlock.dynParentScaleMode
        
            for o in ml_targetDynParents:
                mDynGroup.addDynParent(o)
            mDynGroup.rebuild()
            if self.b_scaleSetup:
                BUILDERUTILS.scaleSetup_dynParentDefaultIndex(
                    self, mHandle, mDynGroup, mBlock=mBlock, ml_targetDynParents=ml_targetDynParents)
            BUILDERUTILS.scaleSetup_scaleSpacePuppetDefault(
                self, mHandle, mBlock, scaleModeAttr='dynParentScaleMode')
        else:
            mc.parentConstraint(self.md_dynTargetsParent['attachDriver'].mNode,
                                mHandle.masterGroup.mNode,maintainOffset = True)
            mc.scaleConstraint(self.md_dynTargetsParent['attachDriver'].mNode,
                                mHandle.masterGroup.mNode,maintainOffset = True)
        
        if mDynGroup and mDynGroup.getMessage('dynFollow'):
            mDynGroup.dynFollow.parent = mMasterDeformGroup
    
    
    #Direct ---------------------------------------------------------------------------------------------
    if mBlock.spaceSwitch_direct:
        for mControl in mRigNull.msgList_get('rigJoints'):
            _short_direct = mControl.p_nameBase
            if mControl.getMessage('dynParentGroup'):
                log.info("|{0}| >> Direct control: {1}".format(_str_func,_short_direct))
                ml_directHandleDynParents = copy.copy(ml_baseDynParents)
                ml_directHandleDynParents.extend(ml_endDynParents)
                
                mDriver = mControl.masterGroup.getParent(asMeta=True)
                if mDriver:
                    ml_directHandleDynParents.insert(0, mDriver)
                    if not mDriver.hasAttr('cgmAlias'):
                        mDriver.addAttr('cgmAlias',_short_direct + '_driver')
                    
                mDynGroup = mControl.dynParentGroup
                log.info("|{0}| >> dynParentSetup : {1}".format(_str_func,mDynGroup))  
                mDynGroup.dynMode = 0
            
                for o in ml_directHandleDynParents:
                    mDynGroup.addDynParent(o)
                mDynGroup.rebuild()        

    
    #...look at ------------------------------------------------------------------------------------------
    if mRigNull.getMessage('lookAtHandle'):
        log.info("|{0}| >> LookAt setup...".format(_str_func))
        
        mPlug_aim = cgmMeta.cgmAttr(mSettings.mNode,'blend_aim',attrType='float',lock=False,keyable=True)
        

        mHeadLookAt = mRigNull.lookAtHandle        
        mHeadLookAt.setAttrFlags(attrs='v')
        
        #...dynParentGroup...
        ml_headLookAtDynParents = copy.copy(ml_baseDynParents)
        ml_headLookAtDynParents.extend(mHeadLookAt.msgList_get('spacePivots',asMeta = True))
        ml_headLookAtDynParents.extend(ml_endDynParents)
        
        if mBlock.addAim == 1:
            ml_headLookAtDynParents.insert(0, mHandle)
        else:
            ml_headLookAtDynParents.insert(0, mRoot)
            
        
        if self.str_addAim != 'handle':
            mPivotResultDriver = mRigNull.getMessage('pivotResultDriver',asMeta=True)
            if mPivotResultDriver:
                ml_headLookAtDynParents.insert(0, mPivotResultDriver)

            
        #mHandle.masterGroup.addAttr('cgmAlias','headRoot')
        
        #Add our parents...
        mDynGroup = mHeadLookAt.dynParentGroup
        log.info("|{0}| >> dynParentSetup : {1}".format(_str_func,mDynGroup))  
    
        for o in ml_headLookAtDynParents:
            mDynGroup.addDynParent(o)
        mDynGroup.rebuild()
        

    #>>  Lock and hide ======================================================================================
    mHandle.visDirect = 0
    
    #>>  Attribute defaults =================================================================================
    
    mRigNull.version = self.d_block['buildVersion']
    mBlock.blockState = 'rig'
    mBlock.UTILS.set_blockNullFormState(mBlock)
    self.UTILS.rigNodes_store(self)


def _proxy_geo_cap_enabled(mBlock, default=True):
    if not mBlock.hasAttr('proxyGeoCap'):
        return default
    return mBlock.getEnumValueString('proxyGeoCap') == 'both'

def _proxy_loft_shaper_curves(mBlock):
    """Same loft targets as form create_prerigLoftMesh (shapers only â€” not subShaper rings)."""
    if mBlock.getMayaAttr('numShapers'):
        ml_handles = mBlock.msgList_get('shaperHandles')
    else:
        ml_handles = mBlock.msgList_get('formHandles')
    ml_loft = []
    for mH in (ml_handles or []):
        mCrv = mH.getMessageAsMeta('loftCurve')
        if mCrv:
            ml_loft.append(mCrv)
    return ml_loft

def _proxy_loft_all_form_curves(mBlock):
    """All form + subShaper loft curves (create_simpleLoftMesh-style â€” for log compare only)."""
    ml_loft = []
    for mH in (mBlock.msgList_get('formHandles') or []):
        mCrv = mH.getMessageAsMeta('loftCurve')
        if mCrv:
            ml_loft.append(mCrv)
        for mSub in (mH.msgList_get('subShapers') or []):
            mCrv = mSub.getMessageAsMeta('loftCurve')
            if mCrv:
                ml_loft.append(mCrv)
    return ml_loft

def _log_handle_proxy_mesh_plan(mBlock, _str_func, str_proxyType, ml_geo, cap_enabled, skin=False):
    _capStr = mBlock.getEnumValueString('proxyGeoCap') if mBlock.hasAttr('proxyGeoCap') else 'n/a'
    ml_shaper = _proxy_loft_shaper_curves(mBlock)
    ml_all = _proxy_loft_all_form_curves(mBlock)
    _geoTypes = [mG.getMayaType() for mG in (ml_geo or [])]
    log.info(cgmGEN.logString_sub(_str_func, 'proxy mesh plan'))
    log.info(cgmGEN.logString_msg(
        _str_func,
        'block={0} | proxyType={1} | proxyGeoCap={2} ({3}) | proxyShape={4} | skin={5}'.format(
            mBlock.p_nameShort,
            str_proxyType,
            _capStr,
            cap_enabled,
            mBlock.getEnumValueString('proxyShape') if mBlock.hasAttr('proxyShape') else 'n/a',
            skin)))
    log.info(cgmGEN.logString_msg(
        _str_func,
        'numShapers={0} | numSubShapers={1} | shaperHandle lofts={2} | form+sub lofts={3}'.format(
            mBlock.getMayaAttr('numShapers'),
            mBlock.getMayaAttr('numSubShapers') if mBlock.hasAttr('numSubShapers') else 'n/a',
            len(ml_shaper),
            len(ml_all))))
    log.info(cgmGEN.logString_msg(
        _str_func,
        'proxyMeshGeo count={0} types={1}'.format(len(ml_geo or []), _geoTypes)))
    if ml_shaper:
        log.info(cgmGEN.logString_msg(
            _str_func,
            'shaper loft curves: {0}'.format([mC.p_nameShort for mC in ml_shaper])))
    if len(ml_all) != len(ml_shaper):
        log.info(cgmGEN.logString_msg(
            _str_func,
            'extra form+sub curves (not used for castMesh): {0}'.format(
                [mC.p_nameShort for mC in ml_all if mC not in ml_shaper])))

def _handle_proxy_finalize_mesh(mMesh, mBlock, cap_enabled, _str_func, path_label):
    """One cap pass: polyCloseBorder on open tube ends (not create_loftMesh collapse rings)."""
    if cap_enabled:
        log.info(cgmGEN.logString_msg(
            _str_func, 'path=polyCloseBorder | after={0}'.format(path_label)))
        mc.polyCloseBorder(mMesh.mNode, ch=False)
    else:
        log.info(cgmGEN.logString_msg(_str_func, 'cap off â€” open ends (no polyCloseBorder)'))
    _node = mc.rename(mMesh.mNode, '{0}_0_geo'.format(mBlock.p_nameBase))
    mMesh = cgmMeta.validateObjArg(_node, 'cgmObject', setClass=True)
    log.info(cgmGEN.logString_msg(_str_func, 'result={0}'.format(mMesh.p_nameShort)))
    return mMesh

def _handle_cast_proxy_mesh(mBlock, cap_enabled, ml_geo, _str_func='handle_cast_proxy_mesh'):
    """
    castMesh proxy/puppet mesh from prerig nurbs or shaper lofts.
    End caps use polyCloseBorder only â€” create_loftMesh cap=False (start/end shapers are already end sections).
    """
    mMesh = None
    _path = None

    if ml_geo and ml_geo[0].getMayaType() == 'nurbsSurface':
        log.info(cgmGEN.logString_msg(
            _str_func,
            'path=nurbsTessellate | source={0} | u={1} v={2}'.format(
                ml_geo[0].p_nameShort, mBlock.loftSplit, mBlock.loftSides)))
        _mesh = RIGCREATE.get_meshFromNurbs(
            ml_geo[0],
            mode='general',
            uNumber=mBlock.loftSplit,
            vNumber=mBlock.loftSides)
        mMesh = cgmMeta.validateObjArg(_mesh, 'cgmObject', setClass=True)
        _path = 'nurbsTessellate'
    else:
        ml_loft = _proxy_loft_shaper_curves(mBlock)
        if len(ml_loft) >= 2:
            _degree = 1 + mBlock.loftDegree
            log.info(cgmGEN.logString_msg(
                _str_func,
                'path=shaperLoft (open) | curves={0} | degree={1} | uSplit={2} | vSplit={3}'.format(
                    len(ml_loft), _degree, mBlock.loftSides, mBlock.loftSplit)))
            _mesh = BUILDUTILS.create_loftMesh(
                [m.mNode for m in ml_loft],
                name='{0}_0_geo'.format(mBlock.p_nameBase),
                degree=_degree,
                uSplit=mBlock.loftSides,
                vSplit=mBlock.loftSplit,
                cap=False,
                deleteHistory=True)
            mMesh = cgmMeta.validateObjArg(_mesh, 'cgmObject', setClass=True)
            _path = 'shaperLoft'

    if not mMesh:
        log.warning(cgmGEN.logString_msg(
            _str_func,
            'castMesh failed | shaper lofts={0} | proxyMeshGeo={1}'.format(
                len(_proxy_loft_shaper_curves(mBlock)), len(ml_geo or []))))
        return None

    return _handle_proxy_finalize_mesh(mMesh, mBlock, cap_enabled, _str_func, _path)


def _handle_proxy_mesh_geo_user_only(mBlock, ml_geo, _str_func):
    """
    geoOnly uses proxyMeshGeo from Proxy Geo add (proxyGeoGroup / *_proxyGeo).
    Skips form prerig loft, proxyHelper cube, and other block-generated entries still on the msgList.
    """
    mProxyGrp = proxyGeo_getGroup(mBlock)
    mBlockProxyHelper = mBlock.getMessageAsMeta('proxyHelper')
    ml_user = []
    for mGeo in ml_geo or []:
        _short = mGeo.p_nameShort
        if mBlockProxyHelper and mGeo.mNode == mBlockProxyHelper.mNode:
            log.info(cgmGEN.logString_msg(_str_func, 'geoOnly skip block proxyHelper | {0}'.format(_short)))
            continue
        if mGeo.getMayaAttr('cgmType') == 'proxyHelper':
            log.info(cgmGEN.logString_msg(_str_func, 'geoOnly skip cgmType=proxyHelper | {0}'.format(_short)))
            continue
        if mProxyGrp and _proxy_geo_under_group(mProxyGrp.mNode, mGeo.mNode):
            ml_user.append(mGeo)
            continue
        if _short.endswith('_proxyGeo'):
            ml_user.append(mGeo)
            continue
        log.info(cgmGEN.logString_msg(
            _str_func, 'geoOnly skip (not user proxy geo) | {0} | parent={1}'.format(
                _short, mGeo.getParent(asMeta=False))))
    log.info(cgmGEN.logString_msg(
        _str_func, 'geoOnly user proxyMeshGeo | kept={0}/{1}'.format(len(ml_user), len(ml_geo or []))))
    return ml_user


def _handle_unite_proxy_pieces(ml_proxy, _str_func):
    if len(ml_proxy) <= 1:
        return ml_proxy
    log.info(cgmGEN.logString_msg(
        _str_func, 'polyUnite proxy pieces | count={0}'.format(len(ml_proxy))))
    _mesh = mc.polyUnite([mObj.mNode for mObj in ml_proxy], ch=False)[0]
    mMesh = cgmMeta.asMeta(_mesh)
    for mObj in ml_proxy[1:]:
        try:
            mObj.delete()
        except Exception:
            pass
    return [mMesh]


def _handle_normalize_proxy_type(str_proxyType, _str_func):
    """comboMesh renamed to geoAdd (cast proxy + user Proxy Geo)."""
    if str_proxyType == 'comboMesh':
        log.info(cgmGEN.logString_msg(
            _str_func, 'proxyType comboMesh is geoAdd (legacy enum)'))
        return 'geoAdd'
    return str_proxyType


def _handle_build_proxy_meshes(mBlock, str_proxyType, ml_geo, cap_enabled, _str_func):
    """
    Build handle proxy/puppet mesh pieces per proxyType.
    geoOnly: user Proxy Geo duplicates only.
    geoAdd: castMesh proxy + user Proxy Geo (formerly comboMesh).
    """
    str_proxyType = _handle_normalize_proxy_type(str_proxyType, _str_func)
    ml_proxy = []
    if str_proxyType == 'geoOnly':
        ml_geo = _handle_proxy_mesh_geo_user_only(mBlock, ml_geo, _str_func)
        if not ml_geo:
            raise ValueError(
                "geoOnly requires proxy mesh geo added via Proxy Geo (proxyGeo_add); none found after filter.")
        log.info(cgmGEN.logString_msg(
            _str_func,
            'path=geoOnly | proxyMeshGeo duplicates only | count={0}'.format(len(ml_geo))))
        for mGeo in ml_geo:
            mMesh = _proxy_geo_duplicate_piece(mGeo, mBlock)
            mMesh.p_parent = False
            ml_proxy.append(mMesh)
        return ml_proxy

    if str_proxyType == 'geoAdd':
        log.info(cgmGEN.logString_msg(
            _str_func, 'path=geoAdd | castMesh proxy + user proxyMeshGeo (comboMesh)'))
        mMesh = _handle_cast_proxy_mesh(mBlock, cap_enabled, [], _str_func)
        if mMesh:
            ml_proxy.append(mMesh)
        ml_user = _handle_proxy_mesh_geo_user_only(mBlock, ml_geo, _str_func)
        for mGeo in ml_user:
            mDup = _proxy_geo_duplicate_piece(mGeo, mBlock)
            mDup.p_parent = False
            ml_proxy.append(mDup)
        if not ml_proxy:
            raise ValueError("geoAdd needs castMesh proxy and/or Proxy Geo add entries; nothing built.")
        return ml_proxy

    _builtLoft = False
    if str_proxyType == 'castMesh':
        mMesh = _handle_cast_proxy_mesh(mBlock, cap_enabled, ml_geo, _str_func)
        if mMesh:
            ml_proxy = [mMesh]
            _builtLoft = True
    if ml_geo:
        if _builtLoft and str_proxyType == 'castMesh':
            log.info(cgmGEN.logString_msg(
                _str_func, 'skip prerig nurbs dup ({0})'.format(str_proxyType)))
        else:
            for mGeo in ml_geo:
                log.debug("|{0}| >> proxyMesh from proxyMeshGeo: {1}".format(_str_func, mGeo))
                if mGeo.getMayaType() == 'nurbsSurface':
                    log.debug("|{0}| >> nurbs tessellate from: {1}".format(_str_func, mGeo))
                    mMesh = RIGCREATE.get_meshFromNurbs(
                        mGeo,
                        mode='general',
                        uNumber=mBlock.loftSplit,
                        vNumber=mBlock.loftSides)
                else:
                    mMesh = _proxy_geo_duplicate_piece(mGeo, mBlock)
                mMesh.p_parent = False
                ml_proxy.append(mMesh)
    return ml_proxy


def create_simpleMesh(self, deleteHistory = True, cap=True, skin = False, parent=False):
    try:
        _str_func = 'create_simpleMesh'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        if self.blockProfile in ['snapPoint']:
            return []
            
        if not self.meshBuild:
            return []
        
        if skin:
            mModuleTarget = self.getMessage('moduleTarget',asMeta=True)
            if not mModuleTarget:
                return log.error("|{0}| >> Must have moduleTarget for skining mode".format(_str_func))
            mModuleTarget = mModuleTarget[0]
            ml_moduleJoints = mModuleTarget.rigNull.msgList_get('moduleJoints')
            if not ml_moduleJoints:
                return log.error("|{0}| >> Must have moduleJoints for skining mode".format(_str_func))        


        if proxyGeo_getGroup(self):
            proxyGeo_refresh(self)#nested geo under the group isn't always on the msgList
        ml_geo = self.msgList_get('proxyMeshGeo')
        ml_proxy = []
        str_setup = self.getEnumValueString('proxyShape')
        str_proxyType = _handle_normalize_proxy_type(self.getEnumValueString('proxyType'), _str_func)
        if str_setup == 'geoOnly' and str_proxyType not in ('geoAdd',):
            str_proxyType = 'geoOnly'

        _cap = _proxy_geo_cap_enabled(self)
        _log_handle_proxy_mesh_plan(self, _str_func, str_proxyType, ml_geo, _cap, skin=skin)
        ml_proxy = _handle_build_proxy_meshes(self, str_proxyType, ml_geo, _cap, _str_func)
        if not ml_proxy and str_proxyType not in ('geoOnly', 'geoAdd'):
            log.debug("|{0}| >> no proxy mesh built".format(_str_func))
        
        
        if not BLOCKUTILS.block_proxy_skip_shader_assignment(self):
            for mGeo in ml_proxy:
                log.debug("|{0}| >> color_mesh: {1}".format(_str_func,mGeo))
                CORERIG.color_mesh(mGeo.mNode)
        
        ml_proxy = _handle_unite_proxy_pieces(ml_proxy, _str_func)

        for i,mMesh in enumerate(ml_proxy):
            if parent and skin:
                mMesh.p_parent=parent
            else:
                mMesh.p_parent = False
            
            if skin:
                mc.skinCluster ([mJnt.mNode for mJnt in ml_moduleJoints],
                                mMesh.mNode,
                                tsb=True,
                                bm=1,
                                maximumInfluences = 3,
                                normalizeWeights = 1, dropoffRate=10)            
            mMesh.rename('{0}_{1}_puppetmesh_geo'.format(self.p_nameBase,i))
        return ml_proxy
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

def build_proxyMesh(self, forceNew = True, puppetMeshMode = False, skin = False, **kws):
    """
    Build our proxyMesh
    """
    _short = self.p_nameShort
    _str_func = '[{0}] > build_proxyMesh'.format(_short)
    log.debug("|{0}| >> ...".format(_str_func))  
    _start = time.time()

    mBlock = self
    
    if self.blockProfile in ['snapPoint']:
        log.debug("|{0}| >> snapPoint".format(_str_func))  
        return False
    
    if not mBlock.meshBuild:
        log.error("|{0}| >> meshBuild off".format(_str_func))                        
        return False
    if skin:
        if not self.atUtils('mesh_skinable'):return False
    
    mModule = self.moduleTarget    
    
    mRigNull = mModule.rigNull
    mSettings = mRigNull.settings
    mPuppet = self.atUtils('get_puppet')
    mMaster = mPuppet.masterControl if mPuppet else None
    mPuppetSettings = mMaster.controlSettings if mMaster else None
    if not mPuppetSettings:
        log.debug("|{0}| >> No puppet/masterControl/controlSettings. Skipping proxyLock wiring.".format(_str_func))
    str_partName = mModule.get_partNameBase()
    mHandle = mRigNull.handle
    
    
    #>> If proxyMesh there, delete ----------------------------------------------------------------------------------- 
    if puppetMeshMode:
        _bfr = mRigNull.msgList_get('puppetProxyMesh',asMeta=True)
        ml_proxyExisting = mRigNull.msgList_get('proxyMesh',asMeta=True)        
        if _bfr:
            log.debug("|{0}| >> puppetProxyMesh detected...".format(_str_func))            
            if forceNew:
                log.debug("|{0}| >> force new...".format(_str_func))                            
                mc.delete([mObj.mNode for mObj in _bfr])
            else:
                return _bfr        
    else:
        _bfr = mRigNull.msgList_get('proxyMesh',asMeta=True)
        if _bfr:
            log.debug("|{0}| >> proxyMesh detected...".format(_str_func))            
            if forceNew:
                log.debug("|{0}| >> force new...".format(_str_func))                            
                mc.delete([mObj.mNode for mObj in _bfr])
            else:
                return _bfr
    
    if not self.proxyType:
        log.info("No proxyType set")                            
        return False
        
    #>> Build bbProxy -----------------------------------------------------------------------------
    mMeshCheck = mBlock.getMessageAsMeta('proxyHelper')
    if proxyGeo_getGroup(mBlock):
        proxyGeo_refresh(mBlock)#nested geo under the group isn't always on the msgList
    ml_geo = mBlock.msgList_get('proxyMeshGeo')
    #if not ml_geo and mMeshCheck:
        #ml_geo = [mMeshCheck]
            
    ml_proxy = []
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    str_setup = self.getEnumValueString('proxyShape')
    str_proxyType = _handle_normalize_proxy_type(self.getEnumValueString('proxyType'), _str_func)
    if str_setup == 'geoOnly' and str_proxyType not in ('geoAdd',):
        str_proxyType = 'geoOnly'

    #Mesh build logic...
    _buildMesh = True
    if puppetMeshMode and ml_proxyExisting:
        _buildMesh = False
        ml_proxy = ml_proxyExisting
    
    if _buildMesh:
        log.warning("|{0}| >> building mesh...".format(_str_func))            
        
        _cap = _proxy_geo_cap_enabled(mBlock)
        _log_handle_proxy_mesh_plan(mBlock, _str_func, str_proxyType, ml_geo, _cap, skin=skin)
        ml_proxy = _handle_build_proxy_meshes(mBlock, str_proxyType, ml_geo, _cap, _str_func)
        if not ml_proxy and str_proxyType not in ('geoOnly', 'geoAdd'):
            log.debug("|{0}| >> no proxy mesh built".format(_str_func))

    if not puppetMeshMode:
        ml_proxy = _handle_unite_proxy_pieces(ml_proxy, _str_func)

    #Connect to setup ------------------------------------------------------------------------------------
    _side = BLOCKUTILS.get_side(self)
    ml_united = []
    
    if puppetMeshMode:
        log.debug("|{0}| >> puppetMesh setup... ".format(_str_func))
        ml_moduleJoints = mRigNull.msgList_get('moduleJoints')
    
        for i,mGeo in enumerate(ml_proxy):
            log.debug("|{0}| >> geo: {1}...".format(_str_func,mGeo))
            
            if ml_proxyExisting:
                mGeo = ml_proxyExisting[i].doDuplicate(po=False)
                mGeo.p_parent = False
                ATTR.break_connection(mGeo.mNode,'v')
                mGeo.v = True
                
            ml_united.append(mGeo)
            
            if skin:
                MRSPOST.skin_mesh(mGeo,[ml_moduleJoints[0]])
            else:
                mGeo.p_parent = ml_moduleJoints[0]
                mGeo.doStore('cgmName',str_partName)
                BLOCKUTILS.nameRoot_tagPartNode(mBlock, mGeo)
                mGeo.addAttr('cgmIterator',i+1)
                mGeo.addAttr('cgmType','proxyPuppetGeo')
                mGeo.doName()            
                mc.makeIdentity(mGeo.mNode, apply = True, t=1, r=1,s=1,n=0,pn=1)
            
            if not BLOCKUTILS.block_proxy_skip_shader_assignment(mBlock):
                CORERIG.color_mesh(mGeo.mNode,_side,'main',transparent=False,proxy=True)
            
        if skin:
            if len(ml_united) > 1:
                _res = mc.polyUniteSkinned([mObj.mNode for mObj in ml_united],ch=False,objectPivot=True)
                _mesh = mc.rename(_res[0],'{0}_UnifiedPuppetProxy_geo'.format(self.p_nameBase))
                mc.rename(_res[1],'{0}_skinCluster'.format(_mesh))
                mMesh = cgmMeta.asMeta(_mesh)
    
                ml_proxy = [mMesh]
            else:
                ml_proxy = ml_united
        

        mRigNull.msgList_connect('puppetProxyMesh', ml_proxy)
        return ml_proxy
    
    
    
    for i,mMesh in enumerate(ml_proxy):
        log.debug("|{0}| >> proxyMesh: {1}".format(_str_func,mMesh))                                
        mMesh.p_parent = ml_rigJoints[0]
        mMesh.rename("{0}_{1}_mesh".format(mBlock.p_nameBase,i))    
    
    for mProxy in ml_proxy:
        if not BLOCKUTILS.block_proxy_skip_shader_assignment(mBlock):
            CORERIG.colorControl(mProxy.mNode,_side,'main',transparent=False,proxy=True)
        mc.makeIdentity(mProxy.mNode, apply = True, t=1, r=1,s=1,n=0,pn=1)
        
        

        #Vis connect -----------------------------------------------------------------------
        mProxy.overrideEnabled = 1
        ATTR.connect("{0}.proxyVis_out".format(mRigNull.mNode),"{0}.visibility".format(mProxy.mNode) )
        if mPuppetSettings:
            ATTR.connect("{0}.proxyLock".format(mPuppetSettings.mNode),"{0}.overrideDisplayType".format(mProxy.mNode) )        
        for mShape in mProxy.getShapes(asMeta=1):
            str_shape = mShape.mNode
            mShape.overrideEnabled = 0
            if mPuppetSettings:
                ATTR.connect("{0}.proxyLock".format(mPuppetSettings.mNode),"{0}.overrideDisplayTypes".format(str_shape) )
        
    mRigNull.msgList_connect('proxyMesh', ml_proxy)
    return ml_proxy







 








