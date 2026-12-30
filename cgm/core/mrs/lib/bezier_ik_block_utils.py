"""
MRS block-level Bezier IK helpers (shapes, controls pickwalk, stretch aim, squash compensate).

Shared by Segment, Head neck, and Limb bezier paths. Solver math lives in ik_utils / bezier_utils.
"""
import copy
import logging

import maya.cmds as mc

import cgm.core.cgm_General as cgmGEN
import cgm.core.cgm_Meta as cgmMeta
import cgm.core.lib.attribute_utils as ATTR
import cgm.core.rig.dynamic_utils as RIGDYN
from cgm.core.cgmPy import validateArgs as VALID
import cgm.core.lib.curve_Utils as CURVES
import cgm.core.lib.distance_utils as DIST
import cgm.core.lib.math_utils as MATH
import cgm.core.lib.position_utils as POS
import cgm.core.lib.rigging_utils as CORERIG
import cgm.core.lib.string_utils as CORESTRING
import cgm.core.lib.rayCaster as RAYS
import cgm.core.rig.constraint_utils as RIGCONSTRAINT
import cgm.core.lib.constraint_utils as CONSTRAINT

log = logging.getLogger(__name__)


def block_squash_inflate_control(mBlock):
    """Block flag for bezier_spline_stretch extraInflateControl (legacy: squashExtraControl)."""
    if mBlock and mBlock.hasAttr('squashInflateControl'):
        return bool(mBlock.squashInflateControl)
    if mBlock and mBlock.hasAttr('squashExtraControl'):
        return bool(mBlock.squashExtraControl)
    return False


def block_squash_inflate_factor_min_max(mBlock, d_squash_stretch=None):
    """
    Block bounds for settings {part}_inflate_inflateFactor_* ramp (get_blendList).
    Prefer squashInflateFactorMin/Max; legacy inflateFactorMin/Max; then squashFactor*.
    """
    _d = d_squash_stretch or {}
    f_min = _d.get('squashInflateFactorMin')
    f_max = _d.get('squashInflateFactorMax')
    if f_min is None and mBlock and mBlock.hasAttr('squashInflateFactorMin'):
        f_min = float(mBlock.squashInflateFactorMin)
    elif f_min is None and mBlock and mBlock.hasAttr('inflateFactorMin'):
        f_min = float(mBlock.inflateFactorMin)
    if f_max is None and mBlock and mBlock.hasAttr('squashInflateFactorMax'):
        f_max = float(mBlock.squashInflateFactorMax)
    elif f_max is None and mBlock and mBlock.hasAttr('inflateFactorMax'):
        f_max = float(mBlock.inflateFactorMax)
    if f_min is None:
        f_min = 0.0
    if f_max is None:
        f_max = 1.0
    if f_max <= f_min and mBlock:
        if mBlock.hasAttr('squashFactorMin') and mBlock.hasAttr('squashFactorMax'):
            f_min = float(mBlock.squashFactorMin)
            f_max = float(mBlock.squashFactorMax)
        if f_max <= f_min:
            f_min, f_max = 0.0, 1.0
    return f_min, f_max


def block_squash_inflate_factor_mode(mBlock, default='midPeak'):
    """
    Block enum for per-joint inflate factor ramp (ik_utils MATH.get_blendList).
    Parallel to squashFactorMode; legacy blocks may still have inflateFactorMode.
    """
    if not mBlock:
        return default
    if mBlock.hasAttr('squashInflateFactorMode'):
        return mBlock.getEnumValueString('squashInflateFactorMode') or default
    if mBlock.hasAttr('inflateFactorMode'):
        return mBlock.getEnumValueString('inflateFactorMode') or default
    return default


def _bezier_inflate_volume_scale_attrs(d_stretch_res, aim_axis):
    l_volume_scale = (d_stretch_res or {}).get('l_volumeScaleAttrs')
    if not l_volume_scale:
        import cgm.core.rig.ik_utils as IKUTIL
        _, _, l_volume_scale = IKUTIL._bezier_stretch_axis_data(aim_axis)
    return l_volume_scale


def bezier_inflate_parent_direct_controls(d_stretch_res, aim_axis, l_entries):
    """
    Wire inflate scale onto direct rig controls (FK-visible).

    Hierarchy insertion only — capture ``masterGroup``'s DAG parent, parent the
    inflate null there, then parent ``masterGroup`` under the inflate null::

        existingParent -> {rig}_inflateScale -> masterGroup -> ...

    l_entries: m_rig, str_plug; optional m_parent if ``masterGroup`` has no parent yet.
    """
    _str_func = 'bezier_inflate_parent_direct_controls'
    if not d_stretch_res or not d_stretch_res.get('inflateDriveDirectParents'):
        return []
    if not l_entries:
        return []

    l_volume_scale = _bezier_inflate_volume_scale_attrs(d_stretch_res, aim_axis)
    ml_inflate_nodes = []
    for d_entry in l_entries:
        m_rig = cgmMeta.validateObjArg(
            d_entry.get('m_rig'), 'cgmObject', noneValid=True)
        m_parent_fallback = cgmMeta.validateObjArg(
            d_entry.get('m_parent'), 'cgmObject', noneValid=True)
        str_scale_plug = d_entry.get('str_plug')
        if not m_rig or not str_scale_plug:
            continue

        m_master = m_rig.getMessageAsMeta('masterGroup')
        if m_master:
            m_dag_parent = m_master.getParent(asMeta=True)
            m_inflate = m_master.doCreateAt('null')
            m_inflate.rename('{0}_inflateScale'.format(m_rig.p_nameBase))
            if m_dag_parent:
                m_inflate.p_parent = m_dag_parent
            elif m_parent_fallback:
                m_inflate.p_parent = m_parent_fallback
            else:
                m_inflate.p_parent = False
            m_master.p_parent = m_inflate
        else:
            m_dag_parent = m_rig.getParent(asMeta=True)
            m_inflate = m_rig.doCreateAt('null')
            m_inflate.rename('{0}_inflateScale'.format(m_rig.p_nameBase))
            if m_dag_parent:
                m_inflate.p_parent = m_dag_parent
            elif m_parent_fallback:
                m_inflate.p_parent = m_parent_fallback
            else:
                m_inflate.p_parent = False
            m_rig.p_parent = m_inflate

        if not m_inflate.hasAttr('cgmTypeModifier'):
            m_inflate.addAttr('cgmTypeModifier', 'inflateScale', lock=True)
        else:
            ATTR.set(m_inflate.mNode, 'cgmTypeModifier', 'inflateScale')

        for str_attr in l_volume_scale:
            ATTR.connect(
                str_scale_plug,
                '{0}.{1}'.format(m_inflate.mNode, str_attr))

        m_rig.connectChildNode(m_inflate, 'inflateScale', 'rigJoint')

        ml_inflate_nodes.append(m_inflate)

    log.info(cgmGEN.logString_msg(
        _str_func, 'wired | count:{0}'.format(len(ml_inflate_nodes))))
    return ml_inflate_nodes


def bezier_inflate_parent_segment_direct_controls(
        mRigNull, d_stretch_res, ml_blendJoints, ml_rigJoints, aim_axis):
    """
    Inflate `{rigJoint}_inflateScale` inserted above each direct ``masterGroup``.

    ``ml_blendJoints`` is a per-index fallback parent only when ``masterGroup`` is
    not parented yet at wire time. Does not replace existing control DAG parents.

    Expects ``inflateDriveDirectParents`` and ``l_inflateDirectPlugs`` on stretch result.
    """
    _str_func = 'bezier_inflate_parent_segment_direct_controls'
    l_plugs = (d_stretch_res or {}).get('l_inflateDirectPlugs') or []
    if not l_plugs:
        return []

    ml_blendJoints = cgmMeta.validateObjListArg(
        ml_blendJoints, 'cgmObject', noneValid=True) or []
    ml_rigJoints = cgmMeta.validateObjListArg(
        ml_rigJoints, 'cgmObject', noneValid=True) or []
    if (not ml_blendJoints or not ml_rigJoints
            or len(ml_blendJoints) != len(ml_rigJoints)):
        log.warning(cgmGEN.logString_msg(
            _str_func,
            'skip | blend:{0} rig:{1}'.format(
                len(ml_blendJoints), len(ml_rigJoints))))
        return []

    l_entries = []
    for d_plug in l_plugs:
        int_i = d_plug.get('i', 0)
        if int_i < 0 or int_i >= len(ml_rigJoints):
            continue
        str_scale_plug = d_plug.get('str_plug')
        if not str_scale_plug:
            continue
        l_entries.append({
            'm_rig': ml_rigJoints[int_i],
            'm_parent': ml_blendJoints[int_i],
            'str_plug': str_scale_plug,
        })

    return segment_inflate_parent_direct_controls(
        d_stretch_res, aim_axis, l_entries)


def segment_inflate_parent_direct_controls(d_stretch_res, aim_axis, l_entries):
    """Segment / limb: wire ``{rig}_inflateScale`` above direct rig controls."""
    return bezier_inflate_parent_direct_controls(d_stretch_res, aim_axis, l_entries)


def segment_inflate_parent_rig_direct_controls(
        mRigNull, d_stretch_res, ml_parent_joints, ml_rigJoints, aim_axis):
    """
    Segment block: parent inflate nulls on ``ml_parent_joints`` (blend or seg chain),
    re-parent each rig direct's masterGroup. Expects ``l_inflateDirectPlugs`` on
    ``d_stretch_res`` (from ``bezier_spline_stretch`` or ``segment_inflate_stretch_result_from_volume_joints``).
    """
    return bezier_inflate_parent_segment_direct_controls(
        mRigNull, d_stretch_res, ml_parent_joints, ml_rigJoints, aim_axis)


def _segment_inflate_volume_plug_from_ik_joint(m_jnt, l_volume_scale):
    """First live driver on volume scale attrs (ribbon legacy may use scaleX/Y)."""
    m_jnt = cgmMeta.validateObjArg(m_jnt, 'cgmObject', noneValid=True)
    if not m_jnt:
        return None
    l_tried = []
    for str_attr in l_volume_scale:
        l_tried.append(str_attr)
        str_plug = ATTR.get_driver('{0}.{1}'.format(m_jnt.mNode, str_attr))
        if str_plug:
            return str_plug
    for str_attr in ('scaleX', 'scaleY', 'scaleZ'):
        if str_attr in l_tried:
            continue
        str_plug = ATTR.get_driver('{0}.{1}'.format(m_jnt.mNode, str_attr))
        if str_plug:
            return str_plug
    return None


_SEGMENT_INFLATE_OVERLAY_SEGMENT_TYPES = (
    'parent', 'ribbon', 'ribbonLive', 'spline', 'curve', 'bezier', 'linear')

# Segment deform ribbon is built in rig_segments (after rig_frame); inflate must wire there.
_SEGMENT_INFLATE_AFTER_DEFORM_RIBBON_TYPES = ('ribbon', 'ribbonLive')


def segment_inflate_direct_parent_joint_list(mRigNull, str_segment_type):
    """DAG parent for `{rig}_inflateScale` — blend on parent segment, else segmentJoints."""
    if not mRigNull:
        return []
    if str_segment_type == 'parent':
        return mRigNull.msgList_get('blendJoints') or []
    return mRigNull.msgList_get('segmentJoints') or []


def segment_inflate_result_from_module_volume(
        self_seg, mBlock, mRigNull, mSettings, ml_volume_joints,
        leave_joint_volume_wiring=True, skip_tip_inflate=False):
    """
    ``rig_inflate`` only: inflate settings + direct-parent plugs from volume
    already on ``ml_volume_joints`` (stretch built in rig_frame / rig_segments).
    """
    if not block_squash_inflate_control(mBlock) or not self_seg.b_squashSetup:
        return None
    ml_volume_joints = cgmMeta.validateObjListArg(
        ml_volume_joints, 'cgmObject', noneValid=True) or []
    mSettings = cgmMeta.validateObjArg(mSettings, noneValid=True)
    if not ml_volume_joints or not mSettings:
        return None
    _d_ss = getattr(self_seg, 'd_squashStretch', None) or {}
    _f_inf_min, _f_inf_max = block_squash_inflate_factor_min_max(mBlock, _d_ss)
    _str_inf_mode = _d_ss.get(
        'squashInflateFactorMode',
        block_squash_inflate_factor_mode(mBlock, 'midPeak'))
    str_part = self_seg.d_module['partName']
    return segment_inflate_stretch_result_from_volume_joints(
        ml_volume_joints,
        mSettings,
        segment_squash_stretch_aim_axis(self_seg),
        '{0}_segInflate'.format(str_part),
        inflate_factor_min=_f_inf_min,
        inflate_factor_max=_f_inf_max,
        inflate_factor_mode=_str_inf_mode,
        inflate_factor_base_name='{0}_inflate'.format(str_part),
        parentGutsTo=mRigNull,
        extra_keyable=True,
        leave_joint_volume_wiring=leave_joint_volume_wiring,
        skip_tip_inflate=skip_tip_inflate)


def segment_inflate_stretch_result_from_volume_joints(
        ml_volume_joints,
        mSettings,
        aim_axis,
        str_base,
        inflate_factor_min=0.0,
        inflate_factor_max=1.0,
        inflate_factor_mode='midPeak',
        inflate_factor_base_name=None,
        parentGutsTo=None,
        extra_keyable=True,
        leave_joint_volume_wiring=False,
        skip_tip_inflate=False):
    """
    Build inflate factor plugs for direct rig controls when volume squash already
    exists on a joint chain (ribbon **segmentJoints**, curve IK joints, etc.).

    ``leave_joint_volume_wiring=True`` for ribbon segment deform: read existing
    ribbon squash drivers only — do not reconnect segment joint scale (inflate
    rides on direct-parent nulls).

    ``skip_tip_inflate=True`` — no tip pass on the chain-end direct (Head: the head
    control must not inherit neck volume; same contract as limb ``skipTipInflate``).

    Returns the same shape as ``bezier_spline_stretch`` inflate slice for
    ``segment_inflate_parent_rig_direct_controls``.
    """
    import cgm.core.rig.ik_utils as IKUTIL

    _str_func = 'segment_inflate_stretch_result_from_volume_joints'
    ml_volume_joints = cgmMeta.validateObjListArg(
        ml_volume_joints, 'cgmObject', noneValid=True) or []
    mSettings = cgmMeta.validateObjArg(mSettings, noneValid=True)
    if len(ml_volume_joints) < 2 or not mSettings:
        log.info(cgmGEN.logString_msg(_str_func, 'skip | joints or settings missing'))
        return None

    _, _, l_volume_scale = IKUTIL._bezier_stretch_axis_data(aim_axis)
    str_inflate_factor_base = inflate_factor_base_name or str_base

    mPlug_inflate, mPlug_inflate_offset = (
        IKUTIL._bezier_stretch_settings_inflate_plugs(mSettings, extra_keyable))
    int_inflate_max_factor_idx = IKUTIL._bezier_stretch_inflate_max_factor_index(
        len(ml_volume_joints), None)
    d_inflate_offset_shared = IKUTIL._bezier_stretch_inflate_offset_shared(
        str_base, mPlug_inflate_offset, int_inflate_max_factor_idx)
    ml_inflate_dg = list(d_inflate_offset_shared.get('ml_nodes') or [])

    l_inflate_factors = MATH.get_blendList(
        len(ml_volume_joints), inflate_factor_max, inflate_factor_min,
        inflate_factor_mode)
    log.info(cgmGEN.logString_msg(
        _str_func,
        'inflateFactor ramp ({0}) mode:{1} min:{2} max:{3}'.format(
            len(ml_volume_joints), inflate_factor_mode,
            inflate_factor_min, inflate_factor_max)))

    md_inflate_factor_plugs = IKUTIL._bezier_stretch_inflate_factor_plugs_ensure(
        mSettings, str_inflate_factor_base, l_inflate_factors,
        int_inflate_max_factor_idx, extra_keyable)

    l_indices_with_volume = []
    for int_i, m_jnt in enumerate(ml_volume_joints[:-1]):
        if _segment_inflate_volume_plug_from_ik_joint(m_jnt, l_volume_scale):
            l_indices_with_volume.append(int_i)
    if not l_indices_with_volume:
        log.info(cgmGEN.logString_msg(
            _str_func, 'skip wiring | no volume drivers on joint chain'))
        return None

    l_inflate_direct_plugs = []
    str_inflate_shift = d_inflate_offset_shared.get('str_shift')

    for int_i, m_jnt in enumerate(ml_volume_joints[:-1]):
        str_vol_scale = _segment_inflate_volume_plug_from_ik_joint(
            m_jnt, l_volume_scale)
        if not str_vol_scale:
            continue
        str_factor_sample, ml_sample = (
            IKUTIL._bezier_stretch_inflate_offset_sample_network(
                str_base, int_i, int_i, int_inflate_max_factor_idx,
                str_inflate_shift, md_inflate_factor_plugs))
        ml_inflate_dg.extend(ml_sample)
        d_inflate = IKUTIL._bezier_stretch_joint_inflate_additive_network(
            str_base, int_i, str_vol_scale,
            str_factor_sample, mPlug_inflate)
        str_inflate_scale = d_inflate['str_scale']
        ml_inflate_dg.extend(d_inflate['ml_nodes'])
        if leave_joint_volume_wiring:
            l_inflate_direct_plugs.append({
                'i': int_i,
                'str_plug': str_inflate_scale,
            })
        else:
            IKUTIL._bezier_stretch_connect_inflate_joint_or_direct(
                m_jnt, l_volume_scale, str_vol_scale, str_inflate_scale,
                True, l_inflate_direct_plugs, int_i)

    if len(ml_volume_joints) >= 1 and not skip_tip_inflate:
        int_tip = len(ml_volume_joints) - 1
        m_tip = ml_volume_joints[int_tip]
        str_tip_vol = _segment_inflate_volume_plug_from_ik_joint(
            m_tip, l_volume_scale)
        if not str_tip_vol and int_tip > 0:
            str_tip_vol = _segment_inflate_volume_plug_from_ik_joint(
                ml_volume_joints[int_tip - 1], l_volume_scale)
        if str_tip_vol:
            int_g = int_tip
            str_factor_sample, ml_sample = (
                IKUTIL._bezier_stretch_inflate_offset_sample_network(
                    str_base, int_tip, int_g, int_inflate_max_factor_idx,
                    str_inflate_shift, md_inflate_factor_plugs))
            ml_inflate_dg.extend(ml_sample)
            d_inflate = IKUTIL._bezier_stretch_joint_inflate_additive_network(
                str_base, int_tip, str_tip_vol,
                str_factor_sample, mPlug_inflate)
            str_inflate_scale = d_inflate['str_scale']
            ml_inflate_dg.extend(d_inflate['ml_nodes'])
            if leave_joint_volume_wiring:
                l_inflate_direct_plugs.append({
                    'i': int_tip,
                    'str_plug': str_inflate_scale,
                })
            else:
                IKUTIL._bezier_stretch_connect_inflate_joint_or_direct(
                    m_tip, l_volume_scale, str_tip_vol, str_inflate_scale,
                    True, l_inflate_direct_plugs, int_tip)

    if parentGutsTo and ml_inflate_dg:
        m_guts_grp = IKUTIL._bezier_stretch_guts_group(str_base, parentGutsTo)
        if m_guts_grp:
            IKUTIL._bezier_stretch_parent_dag_under(ml_inflate_dg, m_guts_grp)

    log.info(cgmGEN.logString_msg(
        _str_func, 'done | plugs:{0}'.format(len(l_inflate_direct_plugs))))
    return {
        'inflateDriveDirectParents': True,
        'l_inflateDirectPlugs': l_inflate_direct_plugs,
        'l_volumeScaleAttrs': l_volume_scale,
    }


def block_bezier_anchor_mode(mBlock):
    """Map block ikSplineBezierMode enum to IK.bezier_spline bezierAnchorMode (uniform | bend)."""
    if not mBlock:
        return 'uniform'
    _attr = 'ikSplineBezierMode'
    if not mBlock.hasAttr(_attr) and mBlock.hasAttr('splineBezierMode'):
        _attr = 'splineBezierMode'
    if mBlock.hasAttr(_attr):
        _mode = mBlock.getEnumValueString(_attr)
        if _mode == 'prerig':
            # prerig: the curve is authored at prerig and passed as useBezierCurve
            # (Head neckIK=bezier / Segment ikSetup=bezier / Limb segmentType=bezier only).
            # bezier_spline has no 'prerig' anchor mode — uniform is only used if no curve is passed.
            if not block_bezier_prerig_curve_active(mBlock):
                log.warning(cgmGEN.logString_msg(
                    'block_bezier_anchor_mode',
                    '{0} | ikSplineBezierMode prerig needs Head neckIK=bezier, Segment ikSetup=bezier or Limb segmentType=bezier — using uniform'.format(
                        mBlock.p_nameShort)))
            return 'uniform'
        if _mode:
            return _mode
    return 'uniform'


def block_bezier_prerig_curve_active(mBlock):
    """
    Prerig-authored bezier gate. True only for:
      - Head: neckBuild + neckIK=bezier + ikSplineBezierMode=prerig
      - Segment: ikSetup=bezier + ikSplineBezierMode=prerig
      - Limb: segmentType=bezier + ikSplineBezierMode=prerig (one curve per roll section, any ikSetup)
    Anything else builds as before.
    """
    if not mBlock:
        return False
    if not mBlock.hasAttr('ikSplineBezierMode'):
        return False
    if mBlock.getMayaAttr('blockType') == 'limb':
        # Ahead of the Segment clause: Limb has no neckIK either, and its ikSetup does not drive the bezier.
        if not mBlock.hasAttr('segmentType') or mBlock.getEnumValueString('segmentType') != 'bezier':
            return False
        return mBlock.getEnumValueString('ikSplineBezierMode') == 'prerig'
    if not mBlock.hasAttr('neckIK'):
        # Segment (no neck attrs): module ikSetup drives the bezier.
        if not mBlock.hasAttr('ikSetup') or not mBlock.ikSetup:
            return False
        if mBlock.getEnumValueString('ikSetup') != 'bezier':
            return False
        return mBlock.getEnumValueString('ikSplineBezierMode') == 'prerig'
    for _attr in ('neckBuild', 'neckIK', 'ikSplineBezierMode'):
        if not mBlock.hasAttr(_attr):
            return False
    if not mBlock.neckBuild:
        return False
    if mBlock.getEnumValueString('neckIK') != 'bezier':
        return False
    return mBlock.getEnumValueString('ikSplineBezierMode') == 'prerig'


def block_bezier_prerig_curve(mBlock, section=None):
    """
    Prerig-authored bezierCurve (prerigNull.bezierPrerigCurve) or None.
    section: Limb roll section as a prerigHandles index (prerigNull.sectionBezierCurve_{section}).
    """
    mPrerigNull = mBlock.getMessageAsMeta('prerigNull') if mBlock else None
    if not mPrerigNull:
        return None
    if section is not None:
        return mPrerigNull.getMessageAsMeta('sectionBezierCurve_{0}'.format(section))
    return mPrerigNull.getMessageAsMeta('bezierPrerigCurve')


def bezier_prerig_curve_cv_positions(mBlock, int_anchor_count, section=None):
    """
    World CV positions of the prerig bezier: where the rig mains and subs end up.

    Raises when the prerig curve is missing or its anchor count no longer matches the bezier mains
    (e.g. ikMidControlNum changed without a prerig rebuild).
    section: Limb roll section as a prerigHandles index — not the rig section index.
    """
    _str_func = 'bezier_prerig_curve_cv_positions'
    mPrerigCurve = block_bezier_prerig_curve(mBlock, section)
    str_fix = 'rebuild prerig' if section is None else 'section {0}: run Create Joint Helpers'.format(section)
    if not mPrerigCurve:
        raise ValueError(
            '{0} | {1} ikSplineBezierMode=prerig but no prerig bezier curve — {2}.'.format(
                _str_func, mBlock.p_nameShort, str_fix))

    # Skip the cluster deformer's intermediate (orig) shape — we want the deformed CVs.
    l_shapes = [_s for _s in (mPrerigCurve.getShapes(asMeta=False) or [])
                if mc.nodeType(_s) == 'bezierCurve'
                and not mc.getAttr('{0}.intermediateObject'.format(_s))]
    if not l_shapes:
        raise ValueError('{0} | {1} has no bezierCurve shape.'.format(
            _str_func, mPrerigCurve.p_nameShort))
    str_shape = l_shapes[0]

    # Bezier interior knots repeat (spans+degree != CV count) and the clustered shape's controlPoints
    # can be sparse — count CV components instead.
    int_cvs = len(mc.ls('{0}.cv[*]'.format(str_shape), flatten=True) or [])
    int_expected = (3 * (int_anchor_count - 1)) + 1
    if int_cvs != int_expected:
        raise ValueError(
            '{0} | prerig bezier has {1} CVs, bezier mains need {2} ({3} anchors) — {4}.'.format(
                _str_func, int_cvs, int_expected, int_anchor_count, str_fix))

    l_cvs = [mc.xform('{0}.cv[{1}]'.format(str_shape, _i), q=True, ws=True, t=True)
             for _i in range(int_cvs)]
    return l_cvs


def bezier_prerig_curve_copy_for_rig(mBlock, str_baseName, int_anchor_count, section=None):
    """
    Static rig copy of the prerig bezier (world CV positions) for IK.bezier_spline useBezierCurve.

    The rig never references prerig nodes directly — block state changes would break it.
    Raises when the prerig curve is missing or its anchor count no longer matches the bezier mains
    (e.g. ikMidControlNum changed without a prerig rebuild).
    section: Limb roll section as a prerigHandles index — not the rig section index.
    """
    _str_func = 'bezier_prerig_curve_copy_for_rig'
    l_cvs = bezier_prerig_curve_cv_positions(mBlock, int_anchor_count, section)
    mBezierCurve = cgmMeta.asMeta(
        CURVES.create_bezier_nurbs_curve('{0}_bezier_crv'.format(str_baseName), l_cvs),
        'cgmObject', setClass=True)
    mBezierCurve.addAttr('cgmName', str_baseName, attrType='string', lock=True)
    mBezierCurve.addAttr('cgmType', 'bezierIKCurve', attrType='string', lock=True)
    mBezierCurve.doName()
    log.info(cgmGEN.logString_msg(
        _str_func, 'from prerig {0} | {1}cvs={2}'.format(
            block_bezier_prerig_curve(mBlock, section).p_nameShort,
            '' if section is None else 'section={0} '.format(section),
            len(l_cvs))))
    return mBezierCurve


# Prerig-authored bezier build (Head / Segment / Limb, block_bezier_prerig_curve_active only) ==============
def prerig_parent_world_space(mObj, mParent):
    """
    Parent a world-space-deformed curve (decomposeMatrix CVs / linearTrack clusters) under mParent
    without double transforms: inheritsTransform off + identity local.

    Parenting keeps world position (local = inverse of mParent); with inheritsTransform off that
    offset would apply to every CV, so reset to identity.
    """
    mObj.p_parent = mParent
    mObj.inheritsTransform = 0
    mc.setAttr('{0}.translate'.format(mObj.mNode), 0, 0, 0)
    mc.setAttr('{0}.rotate'.format(mObj.mNode), 0, 0, 0)
    mc.setAttr('{0}.scale'.format(mObj.mNode), 1, 1, 1)
    mc.setAttr('{0}.shear'.format(mObj.mNode), 0, 0, 0)


def prerig_attach_to_curve_fraction(mHandle, mCrv, parentTo=None, fraction=0.0, mDrivenGroup=None):
    """
    Arc-length attach (motionPath fractionMode) for the prerig bezier.

    Bezier U is per-section, so a percent-parameter attach would bunch joints in short sections;
    fractionMode keeps spacing even as tangents are edited.
    mDrivenGroup: group to pointConstrain (default: mHandle trackGroup, created if missing).
    """
    if mDrivenGroup:
        mTrackGroup = mDrivenGroup
    else:
        if not mHandle.getMessage('trackGroup'):
            mHandle.doGroup(True, True, asMeta=True, typeModifier='track', setClass='cgmObject')
        mTrackGroup = mHandle.trackGroup
    for mConst in mTrackGroup.getConstraintsTo(asMeta=1):
        mConst.delete()

    str_shape = mCrv.getShapes(asMeta=False)[0]
    mMotionPath = cgmMeta.cgmNode(nodeType='motionPath')
    mMotionPath.rename('{0}_bezierPrerig_mp'.format(mHandle.p_nameBase))
    mMotionPath.fractionMode = 1
    mc.connectAttr('{0}.worldSpace[0]'.format(str_shape), '{0}.geometryPath'.format(mMotionPath.mNode))

    mPlug = cgmMeta.cgmAttr(mHandle.mNode, 'param', attrType='float',
                            minValue=0.0, maxValue=1.0, keyable=True, hidden=False)
    mPlug.value = fraction
    mPlug.p_defaultValue = fraction
    mMotionPath.doConnectIn('uValue', mPlug.p_combinedName)

    mTrackLoc = mHandle.doLoc()
    mc.connectAttr('{0}.allCoordinates'.format(mMotionPath.mNode), '{0}.translate'.format(mTrackLoc.mNode))
    mTrackLoc.p_parent = parentTo
    mTrackLoc.v = False
    mc.pointConstraint(mTrackLoc.mNode, mTrackGroup.mNode, maintainOffset=False)


def prerig_bezier_curve_build(mBlock, ml_anchors, f_size, section=None, mParent=None, pickwalk=True):
    """
    Prerig-authored bezier (block_bezier_prerig_curve_active only).

    ml_anchors match the rig bezier mains: first prerig handle, ikMidHelpers, last prerig handle.
    In/out tangent handles are children of their anchor. create_jointHelpers rides joint helpers on
    this curve unless joint count matches handle count, in which case they follow their prerig handles; RIGFRAME.bezier copies it as the IK curve (bezier_prerig_curve_copy_for_rig).
    Tangent rotate does not move the curve. The matching rig sub control and its cast take the
    tangent's world orientation.
    Stores prerigNull.bezierPrerigCurve + msgList bezierPrerigHandles.

    section: Limb roll section as a prerigHandles index. Stores sectionBezierCurve_{section} + msgList
        sectionBezierHandles_{section} instead — interior anchors first, then tangents in curve order.
        The end anchors are frames the artist does not edit, so they are left out.
    mParent: parent for the curve and tangent lines (default prerigNull).
    pickwalk: False when the caller walks the drivers itself (end anchors that are not controls).
    """
    import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES

    _str_func = 'prerig_bezier_curve_build'
    mPrerigNull = mBlock.prerigNull
    mParent = mParent or mPrerigNull
    str_base = mBlock.cgmName if section is None else '{0}_section_{1}'.format(mBlock.cgmName, section)

    l_cvs = CURVES.bezier_cvs_from_anchors([mObj.p_position for mObj in ml_anchors])

    mCurve = cgmMeta.asMeta(
        CURVES.create_bezier_nurbs_curve('{0}_prerigBezier_crv'.format(str_base), l_cvs),
        'cgmObject', setClass=True)
    prerig_parent_world_space(mCurve, mParent)
    mCurve.overrideEnabled = 1
    mCurve.overrideDisplayType = 2  # reference — visible, not selectable (edit via handles)

    # Driver per CV: anchors at 3n, tangents at 3n±1 ----------------------------------------
    ml_drivers = [None] * len(l_cvs)
    ml_tangents = []
    for i, mAnchor in enumerate(ml_anchors):
        ml_drivers[i * 3] = mAnchor
        for str_dir, idx_cv in (('in', (i * 3) - 1), ('out', (i * 3) + 1)):
            if idx_cv < 0 or idx_cv >= len(l_cvs):
                continue
            # bakeScale: size lives in the shape, so the transform scale below only cancels the anchor.
            mTangent = cgmMeta.validateObjArg(
                CURVES.create_fromName('sphere', size=f_size * 5.0, bakeScale=True), 'cgmObject', setClass=True)
            mTangent.doCopyNameTagsFromObject(mAnchor.mNode, ignore=['cgmType', 'cgmTypeModifier'])
            mTangent.doStore('cgmTypeModifier', 'bezier{0}'.format(CORESTRING.capFirst(str_dir)))
            mTangent.doStore('cgmType', 'preHandle')
            mTangent.doName()
            # Match the anchor's orient: parent, zero rotate locally, then place on the CV.
            # Local scale cancels the anchor's world scale so every tangent is the same world size.
            mTangent.p_parent = mAnchor
            mc.setAttr('{0}.rotate'.format(mTangent.mNode), 0, 0, 0)
            l_anchorScale = mc.xform(mAnchor.mNode, q=True, ws=True, scale=True)
            mc.setAttr('{0}.scale'.format(mTangent.mNode),
                       *[1.0 / _s if abs(_s) > 1e-6 else 1.0 for _s in l_anchorScale])
            mTangent.p_position = l_cvs[idx_cv]
            BLOCKSHAPES.color(mBlock, mTangent.mNode, controlType='sub')
            # Rotate is open on module tangents: the matching rig sub takes this world orientation
            # (rig_shapes_bezier_ik_subs).
            # Limb section subs never read it, so section tangents stay locked.
            l_lock = ['sx', 'sy', 'sz', 'v']
            if section is not None:
                l_lock = ['rx', 'ry', 'rz'] + l_lock
            ATTR.set_standardFlags(mTangent.mNode, l_lock)
            ml_drivers[idx_cv] = mTangent
            ml_tangents.append(mTangent)

            # Anchor → tangent line (same linearTrack pattern as rig_shapes_bezier_main_to_sub_track).
            trackcrv, l_clusters = CORERIG.create_at(
                [mAnchor.mNode, mTangent.mNode], 'linearTrack',
                baseName='{0}_{1}_bezierPrerigTrack'.format(mAnchor.p_nameBase, str_dir))
            mTrackCrv = cgmMeta.asMeta(trackcrv)
            prerig_parent_world_space(mTrackCrv, mParent)
            BLOCKSHAPES.color(mBlock, mTrackCrv.mNode, controlType='aux')
            for mShape in mTrackCrv.getShapes(asMeta=True):
                mShape.overrideEnabled = 1
                mShape.overrideDisplayType = 2

    # decomposeMatrix -> controlPoints: no cluster orig shape to filter when the rig copies CVs.
    str_shape = mCurve.getShapes(asMeta=False)[0]
    for i, mDriver in enumerate(ml_drivers):
        mDecomp = cgmMeta.cgmNode(nodeType='decomposeMatrix')
        mDecomp.rename('{0}_bezierCv_{1}_decomp'.format(str_base, i))
        mc.connectAttr('{0}.worldMatrix[0]'.format(mDriver.mNode),
                       '{0}.inputMatrix'.format(mDecomp.mNode))
        mc.connectAttr('{0}.outputTranslate'.format(mDecomp.mNode),
                       '{0}.controlPoints[{1}]'.format(str_shape, i))

    if section is None:
        mPrerigNull.connectChildNode(mCurve.mNode, 'bezierPrerigCurve')
        mPrerigNull.msgList_connect('bezierPrerigHandles', ml_tangents)
    else:
        mPrerigNull.connectChildNode(mCurve.mNode, 'sectionBezierCurve_{0}'.format(section))
        # Anchors before tangents: blockDat load / mirror set handles in this order and tangents are their children.
        mPrerigNull.msgList_connect(
            'sectionBezierHandles_{0}'.format(section), list(ml_anchors[1:-1]) + ml_tangents)

    # Pickwalk in curve order — same as rig bezier_ik_pickwalk_controls:
    # base, base_out, mid_in, mid, mid_out, …, end_in, end. Call after the block's prerig / ikHelpers
    # chains so the anchors' controller parents follow the bezier order in this mode.
    if pickwalk:
        mBlock.UTILS.controller_walkChain(mBlock, ml_drivers, 'prerig')
    log.info(cgmGEN.logString_msg(
        _str_func, 'anchors={0} tangents={1} cvs={2}'.format(
            len(ml_anchors), len(ml_tangents), len(l_cvs))))
    return mCurve


def prerig_bezier_handles_ride(ml_handles, mBezierCurve, mParentNoTrans):
    """
    Interior prerig handles (ml_handles[1:-1]) ride the prerig bezier by arc length, like the joint
    helpers. Replaces the masterGroup's attach_toShape conPoint (constraint + curve loc).
    """
    int_last = len(ml_handles) - 1
    if int_last < 2:
        return
    for i, mHandle in enumerate(ml_handles[1:-1], 1):
        # Explicit lookup: Segment's masterGroup is made without setClass, so attribute access
        # (mHandle.masterGroup) comes back as a list there; Head's comes back as one object.
        l_master = mHandle.getMessage('masterGroup') or []
        if not l_master:
            log.warning(cgmGEN.logString_msg(
                'prerig_bezier_handles_ride',
                '{0} has no masterGroup — left on track curve'.format(mHandle.p_nameShort)))
            continue
        mMasterGroup = cgmMeta.validateObjArg(l_master[0], 'cgmObject')
        for mConst in mMasterGroup.getConstraintsTo(asMeta=1):
            l_targets = []
            if mc.nodeType(mConst.mNode) == 'pointConstraint':
                l_targets = mc.pointConstraint(mConst.mNode, q=True, targetList=True) or []
            mConst.delete()
            if l_targets:
                mc.delete(l_targets)
        prerig_attach_to_curve_fraction(mHandle, mBezierCurve, mParentNoTrans,
                                        float(i) / float(int_last),
                                        mDrivenGroup=mMasterGroup)


def block_ik_bezier_control_shape(mBlock):
    """Segment ikBezierControlShape: ball (FK cube + sphere subs) vs segmentHandle (cast-thin cube + limbSegmentHandle subs)."""
    if mBlock and mBlock.hasAttr('ikBezierControlShape'):
        _mode = mBlock.getEnumValueString('ikBezierControlShape')
        if _mode == 'segmentHandle':
            return 'segmentHandle'
    return 'ball'


def rig_shapes_bezier_cast_aim_vector(self):
    """Cast aim vector for limbSegmentHandle shapes (matches segment rig_shapes)."""
    mBlock = self.mBlock
    d_orients = self.d_orientation or {}
    _castVector = mBlock.getEnumValueString('castVector')
    return d_orients.get('vector{0}'.format(CORESTRING.capFirst(_castVector)))


def rig_shapes_bezier_module_joint_spacing_chain(mRigNull):
    import cgm.core.mrs.lib.builder_utils as BUILDUTILS
    return BUILDUTILS.segment_handle_cast_spacing_joint_chain(mRigNull)


def rig_shapes_bezier_segment_handle_semisphere_size(
        mBlock, offset, scale=1.0, ml_chain=None, mRigNull=None):
    import cgm.core.mrs.lib.builder_utils as BUILDUTILS
    return BUILDUTILS.segment_handle_cast_semisphere_size(
        mBlock, mRigNull, offset, ml_chain=ml_chain, scale=scale)


def rig_shapes_bezier_segment_handle_shape(
        self, mObj, mHandleFactory, aim_vector, offset, scale=1.0,
        control_type='accent', ml_chain=None, cast_origin=None):
    """limbSegmentHandle semiSphere cast (limb bezier subs / neck handleJoints style)."""
    mBlock = self.mBlock
    f_size = rig_shapes_bezier_segment_handle_semisphere_size(
        mBlock, offset, scale, ml_chain=ml_chain, mRigNull=self.mRigNull)
    ml_shapes = self.atBuilderUtils(
        'shapes_fromCast',
        targets=mObj,
        offset=offset,
        aimVector=aim_vector,
        mode='limbSegmentHandle',
        size=f_size,
        castOrigin=cast_origin)
    if not ml_shapes:
        return
    CORERIG.shapeParent_in_place(
        mObj.mNode, ml_shapes[0].mNode, False, replaceShapes=True)
    mHandleFactory.color(mObj.mNode, controlType=control_type)
    try:
        ml_shapes[0].delete()
    except Exception:
        pass


def rig_shapes_fk_shape_cross_size(mFKShape, scale=1.0):
    """Width of a cast FK frame shape (avg of the two smaller axis-box axes)."""
    l_axis = POS.get_axisBox_size(mFKShape.mNode, False)
    return MATH.average(sorted(l_axis)[:2]) * scale


def rig_shapes_closest_fk_shape_idx(v_pos, ml_fkCastTargets):
    idx_best = 0
    f_best = None
    for i, mTar in enumerate(ml_fkCastTargets):
        f_dist = DIST.get_distance_between_points(v_pos, mTar.p_position)
        if f_best is None or f_dist < f_best:
            f_best = f_dist
            idx_best = i
    return idx_best


def rig_shapes_bezier_sub_pos(v_main, v_neighbor):
    """Position 1/3 from main toward neighbor (world space)."""
    f_dist = DIST.get_distance_between_points(v_main, v_neighbor) / 3.0
    v_vec = MATH.get_vector_of_two_points(v_main, v_neighbor)
    return DIST.get_pos_by_vec_dist(v_main, v_vec, f_dist)


def rig_shapes_bezier_ik_shape_from_fk(
        self, mIKControl, mFKShape, str_shape='cube', mSnapSource=None, scale=1.2):
    """IK handle curve sized from FK cast cross-section (ikSetup bezier)."""
    if mSnapSource is None:
        mSnapSource = mIKControl
    f_size = rig_shapes_fk_shape_cross_size(mFKShape, scale)
    _ik_shape = CURVES.create_fromName(str_shape, size=f_size)
    mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject', setClass=True)
    mIKShape.doSnapTo(mSnapSource)
    CORERIG.shapeParent_in_place(
        mIKControl.mNode, mIKShape.mNode, False, replaceShapes=True)


def rig_shapes_bezier_ik_cube_from_fk(self, mIKControl, mSnapSource, mFKShape, scale=1.2):
    rig_shapes_bezier_ik_shape_from_fk(
        self, mIKControl, mFKShape, 'cube', mSnapSource, scale)


def _bezier_cast_cross_sides(mObj, str_meshShape, str_cross, pos_origin):
    """{'x+': distance from pos_origin to the nearest hit, or None on a miss} on mObj's cross axes."""
    d_sides = {}
    for axis in str_cross:
        for d in '+-':
            p = RAYS.get_cast_pos(
                mObj.mNode, axis + d, 'near', str_meshShape,
                startPoint=pos_origin, maxDistance=100000)
            d_sides[axis + d] = (
                DIST.get_distance_between_points(p, pos_origin) if p else None)
    return d_sides


def _bezier_cast_side_center(d_sides, axis):
    """Offset from the cast origin to the midpoint of both hits on axis (0.0 if either missed)."""
    d_pos, d_neg = d_sides[axis + '+'], d_sides[axis + '-']
    if d_pos is None or d_neg is None:
        return 0.0
    return (d_pos - d_neg) / 2.0


def _bezier_cast_outlier_sides(d_sides):
    """Sides over 2x the average of the other real hits. Needs at least 3 hits."""
    l_hits = [v for v in d_sides.values() if v is not None]
    if len(l_hits) < 3:
        return []
    _max = max(l_hits)
    _distCheck = MATH.average([v for v in l_hits if v is not _max]) * 2.0
    return sorted(k for k, v in d_sides.items() if v is not None and v > _distCheck)


def _bezier_cast_recentre(mObj, str_meshShape, str_cross, pos_start):
    """
    Cross-section cast from pos_start, with the origin moved toward the midpoint of the hits.
    None if every cross side misses from pos_start, else a dict:
    pos_origin, d_sides (cast from pos_origin), d_shift (per axis), recentred
    ('yes' / 'no' / 'discarded') and outliers (side keys).
    """
    pos_origin = pos_start
    d_first = _bezier_cast_cross_sides(mObj, str_meshShape, str_cross, pos_origin)
    if all(v is None for v in d_first.values()):
        return None

    # Move the cast origin to the midpoint of the hits so widths are not chords through mObj.
    d_sides = d_first
    d_shift = dict.fromkeys(str_cross, 0.0)
    b_lostHit = False
    for _ in range(2):
        d_step = {axis: _bezier_cast_side_center(d_sides, axis) for axis in str_cross}
        if max(abs(v) for v in d_step.values()) < 0.001:
            break
        for axis in str_cross:
            pos_origin = DIST.get_pos_by_vec_dist(
                pos_origin, MATH.get_obj_vector(mObj.mNode, axis + '+'), d_step[axis])
            d_shift[axis] += d_step[axis]
        d_recast = _bezier_cast_cross_sides(
            mObj, str_meshShape, str_cross, list(pos_origin))
        b_lostHit = any(
            d_sides[k] is not None and d_recast[k] is None for k in d_sides)
        d_sides = d_recast
        if b_lostHit:
            break

    b_moved = any(d_shift.values())
    str_recentred = 'yes' if b_moved else 'no'
    l_outliers = _bezier_cast_outlier_sides(d_sides)
    if b_moved and (b_lostHit or l_outliers):
        str_recentred = 'discarded'
        d_sides = d_first
        d_shift = dict.fromkeys(str_cross, 0.0)
        pos_origin = pos_start
        l_outliers = _bezier_cast_outlier_sides(d_sides)

    return {'pos_origin': list(pos_origin), 'd_sides': d_sides, 'd_shift': d_shift,
            'recentred': str_recentred, 'outliers': l_outliers}


def rig_shapes_bezier_cast_mesh_spans(self, mObj, str_meshShape, offset):
    """
    Cross-section cast at mObj (bezier main cube sizing), re-centred inside the mesh.
    Returns (md_span, md_center, str_note): size per local axis, offset from mObj per local
    axis, and what happened for logging. None if every cross side misses.
    """
    _str_func = 'rig_shapes_bezier_cast_mesh_spans'
    str_orientation = self.d_orientation['str']
    str_cross = str_orientation[1:3]
    dist_fallback = offset * 5
    d_cast = _bezier_cast_recentre(mObj, str_meshShape, str_cross, mObj.p_position)
    if not d_cast:
        log.info(cgmGEN.logString_msg(
            _str_func, 'cast fallback | name: {0} | all cross sides missed'.format(
                mObj.p_nameShort)))
        return None
    d_sides = d_cast['d_sides']
    d_shift = d_cast['d_shift']
    str_recentred = d_cast['recentred']
    l_outliers = d_cast['outliers']

    mBlock = self.mBlock
    f_aim = (
        mBlock.getMayaAttr('jointRadius') if mBlock.hasAttr('jointRadius') else None)
    if not f_aim:
        f_aim = offset

    md_span = {str_orientation[0]: f_aim}
    md_center = {str_orientation[0]: 0.0}
    for axis in str_cross:
        l_use = [d_sides[k] for k in (axis + '+', axis + '-')
                 if d_sides[k] is not None and k not in l_outliers]
        md_center[axis] = 0.0
        if len(l_use) == 2:
            md_span[axis] = l_use[0] + l_use[1]
            md_center[axis] = d_shift[axis] + _bezier_cast_side_center(d_sides, axis)
        elif l_use:
            md_span[axis] = l_use[0] * 2.0
        else:
            md_span[axis] = dist_fallback * 2.0

    str_note = 'recentred: {0} | missed: {1} | outlier: {2}'.format(
        str_recentred, sorted(k for k, v in d_sides.items() if v is None), l_outliers)
    return md_span, md_center, str_note


def rig_shapes_bezier_main_cast_box_size(self, mMain, offset=None):
    """
    Cube ([sx,sy,sz], [cx,cy,cz], str_note) from proxy cast — aim axis uses jointRadius (limb bezier mains).
    Center is the cube offset from mMain along its local axes. None if the cast fails.
    """
    _str_func = 'rig_shapes_bezier_main_cast_box_size'
    offset = offset if offset is not None else getattr(self, 'v_offset', None)
    if not offset and getattr(self, 'mPuppet', None):
        offset = self.mPuppet.atUtils('get_shapeOffset')
    mMesh = self.mBlock.atUtils('get_castMesh', True)
    if not mMesh:
        log.warning(cgmGEN.logString_msg(_str_func, 'no cast mesh'))
        return None
    try:
        str_meshShape = mMesh.getShapes()[0]
        _spans = rig_shapes_bezier_cast_mesh_spans(
            self, mMain, str_meshShape, offset)
    except Exception as err:
        log.warning(cgmGEN.logString_msg(
            _str_func, 'cast fail {0} | {1}'.format(mMain.p_nameShort, err)))
        _spans = None
    finally:
        try:
            mMesh.delete()
        except Exception:
            pass
    if not _spans:
        return None
    md_span, md_center, str_note = _spans
    return [md_span[a] for a in 'xyz'], [md_center[a] for a in 'xyz'], str_note


def rig_shapes_bezier_main_cube_cast_sized(
        self, mMain, mFKShape=None, offset=None, scale=1.2):
    """
    Cast-thin cube on main IK (jointRadius on aim); FK fallback if cast fails.
    A cast cube shape is centered between the cross-axis hits; mMain itself does not move.
    """
    _str_func = 'rig_shapes_bezier_main_cube_cast_sized'
    offset = offset if offset is not None else getattr(self, 'v_offset', None)
    _cast = rig_shapes_bezier_main_cast_box_size(self, mMain, offset)
    l_size, l_center, str_note = _cast if _cast else (None, None, 'no cast')
    if not l_size and mFKShape:
        log.info(cgmGEN.logString_msg(
            _str_func, 'cast fallback | name: {0} | using FK cross size'.format(
                mMain.p_nameShort)))
        f_cross = rig_shapes_fk_shape_cross_size(mFKShape, scale)
        mBlock = self.mBlock
        f_aim = (
            mBlock.getMayaAttr('jointRadius')
            if mBlock.hasAttr('jointRadius') else None)
        if not f_aim:
            f_aim = offset or 1.0
        _d_orient = self.d_orientation or {}
        str_aim = (_d_orient.get('stringAim') or '{0}+'.format(
            _d_orient.get('str', 'zyx')[0]))[0].lower()
        l_size = [f_cross, f_cross, f_cross]
        l_size[{'x': 0, 'y': 1, 'z': 2}.get(str_aim, 2)] = f_aim
    if not l_size:
        return
    _ik_shape = CURVES.create_fromName('cube', size=l_size, bakeScale=True)
    mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject', setClass=True)
    mIKShape.doSnapTo(mMain)
    if l_center:
        pos_center = mMain.p_position
        for str_axis, f_center in zip('xyz', l_center):
            pos_center = DIST.get_pos_by_vec_dist(
                pos_center, MATH.get_obj_vector(mMain.mNode, str_axis + '+'), f_center)
        mIKShape.p_position = pos_center
    log.info(cgmGEN.logString_msg(
        _str_func, 'main cast | name: {0} | center offset: {1} | size: {2} | {3}'.format(
            mMain.p_nameShort,
            [round(v, 3) for v in l_center or [0.0, 0.0, 0.0]],
            [round(v, 3) for v in l_size], str_note)))
    CORERIG.shapeParent_in_place(
        mMain.mNode, mIKShape.mNode, False, replaceShapes=True)


def rig_shapes_bezier_main_fk_idx(self, mMain, mRigNull, mBlock, ml_fkCastTargets,
                                  ml_fkShapes, mControlIK, mControlIKBase):
    int_handle_end = getattr(self, 'int_handleEndIdx', -1)
    int_seg_base = getattr(self, 'int_segBaseIdx', 0)
    m_chain_start = mRigNull.getMessageAsMeta('bezierIKChainStart')
    m_chain_end = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    if m_chain_start and mMain == m_chain_start:
        if segment_bezier_ik_uses_hips_chain_mains(mBlock):
            return 0
        return min(int_seg_base, len(ml_fkShapes) - 1)
    if m_chain_end and mMain == m_chain_end:
        idx = int_handle_end
        if abs(idx) > len(ml_fkShapes):
            idx = -1
        return idx
    if mMain == mControlIKBase:
        return min(int_seg_base, len(ml_fkShapes) - 1)
    if mMain == mControlIK:
        idx = int_handle_end
        if abs(idx) > len(ml_fkShapes):
            idx = -1
        return idx
    for i, mMid in enumerate(self.ml_ikMidControls):
        if mMain == mMid:
            return rig_shapes_closest_fk_shape_idx(
                self.ml_ikMidHelpers[i].p_position, ml_fkCastTargets)
    return 0


def rig_shapes_bezier_main_ik_type(mMain, mHandleFactory):
    mMain.doStore('cgmTypeModifier', 'ikBezier')
    mMain.doStore('cgmType', 'handle')
    mMain.doName()
    mHandleFactory.color(mMain.mNode, controlType='main')


def rig_shapes_bezier_main_name_from_prerig(self, mMain, int_prerigIdx):
    """
    Name a start/end bezier main from the prerig start/end handle (block nameList_0 / nameList_-1).
    Applies only when that nameList entry is set (same read as block_utils.prerigHandles_getNameDat);
    empty entry -> return False and leave the main's existing name tags untouched.
    int_prerigIdx: 0 = start (nameList_0), -1 = end (nameList_-1). Call before doName / type tagging.
    """
    mBlock = self.mBlock
    l_nameAttrs = ATTR.datList_getAttrs(mBlock.mNode, 'nameList')
    if not l_nameAttrs or not mBlock.getMayaAttr(l_nameAttrs[int_prerigIdx]):
        return False
    # Same call/count as segment.py prerig naming (default count = numControls); [node, attr] values resolve like nameHandles.
    d_nameDat = mBlock.atUtils('prerigHandles_getNameDat', False)[int_prerigIdx]
    for k in ('cgmName', 'cgmDirection', 'cgmPosition', 'cgmNameRoot'):
        v = d_nameDat.get(k)
        if v is None:
            continue
        if isinstance(v, list):
            v = ATTR.get(v[0], v[1])
        mMain.doStore(k, v)
    # Special start/end names carry no iterator; blank one copied from the fk/ik joint (same blanking as doStore('cgmDirection','') in block_utils).
    if not d_nameDat.get('cgmIterator') and mMain.getMayaAttr('cgmIterator'):
        mMain.doStore('cgmIterator', '')
    return True


def rig_shapes_bezier_ik_apply_from_fk(
        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory, skip_base_end=False,
        use_prerig_names=False):
    """Bezier IK cube mains + ikBezier typing (segment / head rig_shapes)."""
    mRigNull = self.mRigNull
    mBlock = self.mBlock
    str_shape_mode = block_ik_bezier_control_shape(mBlock)
    int_handle_end = getattr(self, 'int_handleEndIdx', -1)
    int_seg_base = getattr(self, 'int_segBaseIdx', 0)
    offset = getattr(self, 'v_offset', None)

    if not ml_fkShapes:
        log.warning(cgmGEN.logString_msg(
            'rig_shapes_bezier_ik_apply_from_fk', 'skip | missing fk shapes'))
        return

    def _shape_main(mIKControl, mSnapSource, mFKShape):
        if str_shape_mode == 'segmentHandle':
            rig_shapes_bezier_main_cube_cast_sized(
                self, mIKControl, mFKShape, offset=offset)
        else:
            rig_shapes_bezier_ik_cube_from_fk(
                self, mIKControl, mSnapSource, mFKShape)
        rig_shapes_bezier_main_ik_type(mIKControl, mHandleFactory)

    if not skip_base_end:
        mControlIK = mRigNull.getMessageAsMeta('controlIK')
        if mControlIK:
            idx = int_handle_end
            if abs(idx) > len(ml_fkShapes):
                idx = -1
            mSnapEnd = getattr(mBlock, 'ikEndHandle', None) or mControlIK
            if use_prerig_names:
                rig_shapes_bezier_main_name_from_prerig(self, mControlIK, -1)
            _shape_main(mControlIK, mSnapEnd, ml_fkShapes[idx])

        mControlIKBase = mRigNull.getMessageAsMeta('controlIKBase')
        if mControlIKBase:
            idx = min(int_seg_base, len(ml_fkShapes) - 1)
            mSnapStart = getattr(mBlock, 'ikStartHandle', None) or mControlIKBase
            if use_prerig_names:
                rig_shapes_bezier_main_name_from_prerig(self, mControlIKBase, 0)
            _shape_main(mControlIKBase, mSnapStart, ml_fkShapes[idx])

    for i, mHelper in enumerate(self.ml_ikMidControls):
        idx = rig_shapes_closest_fk_shape_idx(
            self.ml_ikMidHelpers[i].p_position, ml_fkCastTargets)
        _shape_main(mHelper, self.ml_ikMidHelpers[i], ml_fkShapes[idx])


def rig_shapes_bezier_segment_hips_chain_mains(
        self, ml_fkJoints, ml_fkShapes, mHandleFactory, ml_ikJoints=None):
    """
    Segment ikSetup=bezier + ikBase=hips: bezier mains on FK chain ends (not prerig IK helpers).
    Hip/chest controlIKBase/controlIK keep ribbon-style shapes from ik_base / ik_end.
    rig_shapes: snap chain start/end to ikJoints ends (masterGroup parenting at rig_frame).
    """
    _str_func = 'rig_shapes_bezier_segment_hips_chain_mains'
    mRigNull = self.mRigNull
    mBlock = self.mBlock
    if not ml_fkJoints or not ml_fkShapes:
        log.warning(cgmGEN.logString_msg(_str_func, 'skip | missing fk joints/shapes'))
        return
    if not ml_ikJoints:
        ml_ikJoints = mRigNull.msgList_get('ikJoints', asMeta=True)
    if not ml_ikJoints:
        log.warning(cgmGEN.logString_msg(_str_func, 'skip | missing ikJoints'))
        return

    int_handle_end = getattr(self, 'int_handleEndIdx', -1)
    str_shape_mode = block_ik_bezier_control_shape(mBlock)
    offset = getattr(self, 'v_offset', None)

    m_ik_start = ml_ikJoints[0]
    m_shape_start = ml_fkShapes[0]

    idx_end = int_handle_end
    if abs(idx_end) > len(ml_ikJoints):
        idx_end = -1
    idx_shape_end = int_handle_end
    if abs(idx_shape_end) > len(ml_fkShapes):
        idx_shape_end = -1
    m_ik_end = ml_ikJoints[idx_end]
    m_shape_end = ml_fkShapes[idx_shape_end]

    l_build = (
        ('bezierIKChainStart', m_ik_start, m_ik_start, m_shape_start),
        ('bezierIKChainEnd', m_ik_end, m_ik_end, m_shape_end),
    )

    for str_msg, m_snap, m_name_src, m_fk_shape in l_build:
        mMain = m_snap.doCreateAt(setClass=True)
        mMain.doSnapTo(m_snap)
        mMain.doCopyNameTagsFromObject(
            m_name_src.mNode,
            ignore=['cgmType', 'cgmTypeModifier', 'cgmNameModifier', 'cgmAlias'])
        rig_shapes_bezier_main_name_from_prerig(
            self, mMain, 0 if m_snap.mNode == m_ik_start.mNode else -1)
        mMain.doStore('cgmNameModifier', 'bezierChain')
        if str_shape_mode == 'segmentHandle':
            rig_shapes_bezier_main_cube_cast_sized(
                self, mMain, m_fk_shape, offset=offset)
        else:
            rig_shapes_bezier_ik_cube_from_fk(
                self, mMain, m_snap, m_fk_shape)
        rig_shapes_bezier_main_ik_type(mMain, mHandleFactory)
        mRigNull.connectChildNode(mMain, str_msg, 'rigNull')
        log.info(cgmGEN.logString_msg(
            _str_func, '{0} | {1}'.format(str_msg, mMain.p_nameShort)))


def rig_frame_bezier_segment_hips_chain_master_groups(mRigNull, mBlock):
    """
    Hips bezier chain: parent chain start/end MODULECONTROL masterGroups under
    controlIKBase and controlIK (after those IK controls are on the IK group).
    """
    _str_func = 'rig_frame_bezier_segment_hips_chain_master_groups'
    if not segment_bezier_ik_uses_hips_chain_mains(mBlock):
        return

    m_ik_base = mRigNull.getMessageAsMeta('controlIKBase')
    m_ik_end = mRigNull.getMessageAsMeta('controlIK')
    m_chain_start = mRigNull.getMessageAsMeta('bezierIKChainStart')
    m_chain_end = mRigNull.getMessageAsMeta('bezierIKChainEnd')

    l_pairs = (
        (m_chain_start, m_ik_base, 'bezierIKChainStart', 'controlIKBase'),
        (m_chain_end, m_ik_end, 'bezierIKChainEnd', 'controlIK'),
    )
    for m_chain, m_ik_parent, str_chain, str_ik in l_pairs:
        if not m_chain or not m_ik_parent:
            log.warning(cgmGEN.logString_msg(
                _str_func, 'skip | missing {0} or {1}'.format(str_chain, str_ik)))
            continue
        m_master = m_chain.masterGroup
        if not m_master:
            log.warning(cgmGEN.logString_msg(
                _str_func, 'skip | no masterGroup on {0}'.format(
                    m_chain.p_nameShort)))
            continue
        m_master.p_parent = m_ik_parent
        log.info(cgmGEN.logString_msg(
            _str_func,
            '{0}.masterGroup -> {1}'.format(
                m_chain.p_nameShort, m_ik_parent.p_nameShort)))


def rig_frame_bezier_ik_track_vis(mRigNull, mPlug_IKon, ml_track_curves=None):
    """Bezier main→sub track curves follow FK/IK vis (result_IKon)."""
    ml_tracks = ml_track_curves or mRigNull.msgList_get('bezierIKTrackCurves') or []
    str_vis = mPlug_IKon.p_combinedShortName
    for mTrack in ml_tracks:
        mTrack = cgmMeta.validateObjArg(mTrack, 'cgmObject', noneValid=True)
        if not mTrack:
            continue
        for mShape in mTrack.getShapes(asMeta=True):
            mShape.overrideEnabled = 1
            ATTR.connect(str_vis, '{0}.overrideVisibility'.format(mShape.mNode))


def rig_shapes_bezier_main_to_sub_track(self, mMain, mSub, str_nameMod, mHandleFactory):
    """Linear track curve main → sub (limb midIK / knee pattern)."""
    str_base = '{0}_{1}_bezierSubTrack'.format(mMain.p_nameBase, str_nameMod)
    trackcrv, l_clusters = CORERIG.create_at(
        [mMain.mNode, mSub.mNode],
        'linearTrack',
        baseName=str_base)
    mTrackCrv = cgmMeta.asMeta(trackcrv)
    mTrackCrv.p_parent = self.mModule
    mHandleFactory.color(mTrackCrv.mNode, controlType='aux')
    for mShape in mTrackCrv.getShapes(asMeta=True):
        mShape.overrideEnabled = 1
        mShape.overrideDisplayType = 2
    return mTrackCrv


def rig_shapes_bezier_main_slot_key(mMain, ml_bezierMainIK, mControlIKBase, mControlIK):
    """Slot id for md_bezierIKSubsBySlot: base | midN | end (vocabulary, not DAG names)."""
    if mControlIKBase and mMain == mControlIKBase:
        return 'base'
    if mControlIK and mMain == mControlIK:
        return 'end'
    int_mid = 0
    for m in ml_bezierMainIK:
        if mControlIKBase and m == mControlIKBase:
            continue
        if mControlIK and m == mControlIK:
            continue
        int_mid += 1
        if m == mMain:
            return 'mid{0}'.format(int_mid)
    return 'mid0'


def bezier_ik_stretch_aim_axis(self):
    """Joint aim axis for bezier_spline_stretch (not rotate-order string)."""
    return segment_squash_stretch_aim_axis(self)


def segment_squash_stretch_aim_axis(self):
    """Volume squash / inflate aim axis for segment blocks (not rotate-order string)."""
    str_aim = self.d_orientation.get('stringAim') or self.d_orientation['str'][0]
    return str(str_aim)[0].lower()


def squash_ik_fk_blend_segment_scale_compensate(self,
                                              ml_ikJoints=None,
                                              ml_fkJoints=None,
                                              ml_blendJoints=None):
    """segmentScaleCompensate on ik/fk/blend chains when squash stretch is active."""
    if not self.b_squashSetup:
        return
    for ml in (ml_ikJoints, ml_fkJoints, ml_blendJoints):
        if not ml:
            continue
        for mJnt in ml:
            mJnt.segmentScaleCompensate = True


def bezier_ik_mid_controls_from_rigNull(mRigNull):
    """Mid IK mains from rigNull msgList (or legacy single message)."""
    if not mRigNull:
        return []
    ml_mid = list(mRigNull.msgList_get('controlSegMidIK') or [])
    if not ml_mid:
        m_single = mRigNull.getMessageAsMeta('controlSegMidIK')
        if m_single:
            ml_mid = [m_single]
    return ml_mid


def bezier_ik_bezier_main_ik_list(mIKBaseControl, ml_ikMidControls, mIKControl):
    """Anchor mains in rig_shapes / rig_frame wire order."""
    ml_bezierMainIK = []
    if mIKBaseControl:
        ml_bezierMainIK.append(mIKBaseControl)
    if ml_ikMidControls:
        ml_bezierMainIK.extend(ml_ikMidControls)
    if mIKControl:
        ml_bezierMainIK.append(mIKControl)
    return ml_bezierMainIK


def segment_bezier_ik_uses_hips_chain_mains(mBlock):
    """Segment ikSetup=bezier + ikBase=hips: hip/chest IK + separate chain bezier mains."""
    if not mBlock or not mBlock.ikSetup:
        return False
    if mBlock.getEnumValueString('ikSetup') != 'bezier':
        return False
    if mBlock.getEnumValueString('ikBase') != 'hips':
        return False
    return True


def segment_bezier_ik_mid_span_drivers(mRigNull, md_subs_by_slot=None):
    """
    Bezier module IK mid follow: span between chain start/end mains.
    Drivers = start main forward sub + end main back sub (fallback to mains).
    """
    ml_mains = bezier_ik_resolve_main_ik_list(mRigNull)
    if len(ml_mains) < 2:
        return None
    m_start = ml_mains[0]
    m_end = ml_mains[-1]
    m_slot_base = (
        mRigNull.getMessageAsMeta('bezierIKChainStart')
        or mRigNull.getMessageAsMeta('controlIKBase'))
    m_slot_end = (
        mRigNull.getMessageAsMeta('bezierIKChainEnd')
        or mRigNull.getMessageAsMeta('controlIK'))
    md_subs = dict(md_subs_by_slot or {})
    if not md_subs:
        for mMain in ml_mains:
            str_slot = rig_shapes_bezier_main_slot_key(
                mMain, ml_mains, m_slot_base, m_slot_end)
            str_attr = bezier_ik_slot_msglist_attr(str_slot)
            if mRigNull.msgList_exists(str_attr):
                md_subs[str_slot] = mRigNull.msgList_get(str_attr) or []
    str_slot_start = rig_shapes_bezier_main_slot_key(
        m_start, ml_mains, m_slot_base, m_slot_end)
    str_slot_end = rig_shapes_bezier_main_slot_key(
        m_end, ml_mains, m_slot_base, m_slot_end)
    _ml_back_s, ml_fwd_s = bezier_ik_subs_split_by_modifier(
        md_subs.get(str_slot_start, []))
    ml_back_e, _ml_fwd_e = bezier_ik_subs_split_by_modifier(
        md_subs.get(str_slot_end, []))
    m_fwd = ml_fwd_s[0] if ml_fwd_s else m_start
    m_back = ml_back_e[0] if ml_back_e else m_end
    return m_fwd, m_back, m_start, m_end, ml_mains


def segment_bezier_module_ik_mid_setup(
        self, mIKGroup, mIKBaseControl, mIKControl, ml_ikJoints):
    """
    Segment ikSetup=bezier + parent (module bezier mains): honor ikMidSetup using
    bezier start/end span drivers (not ribbonIKDrivers). Matches limb bezier mid contract.
    """
    import cgm.core.rig.ik_utils as IK
    import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES

    _str_func = 'segment_bezier_module_ik_mid_setup'
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mModule = self.mModule
    ml_handles = self.ml_ikMidControls or []
    if not ml_handles:
        return

    _str_mode = mBlock.getEnumValueString('ikMidSetup')
    if _str_mode == 'none':
        return

    _span = segment_bezier_ik_mid_span_drivers(
        mRigNull, getattr(self, 'md_bezierIKSubsBySlot', None))
    if not _span:
        log.warning(cgmGEN.logString_msg(
            _str_func, 'skip | need 2+ bezier mains on rigNull'))
        return
    m_fwd, m_back, m_start, m_end, _ml_mains = _span
    ml_span_drivers = [m_fwd, m_back]

    log.info(cgmGEN.logString_msg(
        _str_func,
        'ikMidSetup={0} | mids={1} | span {2} -> {3}'.format(
            _str_mode,
            len(ml_handles),
            m_fwd.p_nameShort,
            m_back.p_nameShort)))

    _base = '{0}_midBezier'.format(self.d_module['partName'])

    for mHandle in ml_handles:
        mHandle.masterGroup.parent = mIKGroup
        mDriver = mHandle.doCreateAt('joint', setClass='cgmObject')
        mDriver.rename('{0}_mainDriver'.format(mHandle.p_nameBase))
        mDriver.p_parent = mHandle.masterGroup
        mHandle.doStore('mainDriver', mDriver.mNode, 'msg')

    if _str_mode == 'ribbon':
        ml_mid_track = [m_start] + list(ml_handles) + [m_end]
        d_mid = {
            'jointList': [mJnt.mNode for mJnt in ml_mid_track],
            'baseName': '{0}_midRibbon'.format(_base),
            'driverSetup': None,
            'squashStretch': None,
            'msgDriver': 'masterGroup',
            'specialMode': 'noStartEnd',
            'paramaterization': 'floating',
            'connectBy': 'constraint',
            'influences': ml_span_drivers,
            'moduleInstance': mModule}
        IK.ribbon(**d_mid)

    elif _str_mode == 'prntConstraint':
        _l_targets = [mObj.mNode for mObj in ml_span_drivers]
        for mHandle in ml_handles:
            _pc = mc.parentConstraint(
                _l_targets, mHandle.masterGroup.mNode, maintainOffset=True)
            _vList = DIST.get_normalizedWeightsByDistance(
                mHandle.masterGroup.mNode, _l_targets)
            CONSTRAINT.set_weightsByDistance(_pc[0], _vList)

    elif _str_mode in ['linearTrack', 'cubicTrack']:
        _track_curve, _l_clusters = CORERIG.create_at(
            [mObj.mNode for mObj in ml_span_drivers],
            _str_mode,
            baseName='{0}_mid{1}'.format(_base, _str_mode))
        m_crv = cgmMeta.asMeta(_track_curve)
        m_shape = cgmMeta.asMeta(m_crv.getShapes()[0])
        ml_clusters = cgmMeta.asMeta([s[1] for s in _l_clusters])
        for m_obj in [m_crv] + ml_clusters:
            m_obj.overrideEnabled = 1
            cgmMeta.cgmAttr(mModule.rigNull.mNode, 'gutsVis', lock=False).doConnectOut(
                '%s.%s' % (m_obj.mNode, 'overrideVisibility'))
            cgmMeta.cgmAttr(mModule.rigNull.mNode, 'gutsLock', lock=False).doConnectOut(
                '%s.%s' % (m_obj.mNode, 'overrideDisplayType'))
        m_crv.p_parent = mModule.rigNull.mNode
        for mHandle in ml_handles:
            BLOCKSHAPES.attachToCurve(
                mHandle,
                m_crv,
                m_shape,
                parentTo=mModule.rigNull.mNode,
                trackLink='masterGroup')
            mc.orientConstraint(
                m_fwd.mNode,
                mHandle.masterGroup.mNode,
                maintainOffset=True)
    else:
        raise ValueError(
            '{0} | unknown ikMidSetup: {1}'.format(_str_func, _str_mode))


def segment_bezier_module_ik_mid_uses_bezier_span(mBlock):
    """Segment bezier rig_frame: mid follow uses bezier mains, not ribbonIKDrivers."""
    if not mBlock or not mBlock.ikSetup:
        return False
    return mBlock.getEnumValueString('ikSetup') == 'bezier'


def segment_bezier_ik_module_start_end_controls(mRigNull,
                                                  ml_ik_mid_controls=None,
                                                  mBlock=None):
    """
    Segment module IK spline start/end anim controls for ``rig_frame`` / ``rig_cleanUp``.

    ``ikSetup=bezier`` and ``ikBase`` not **hips** / **head**: first and last entries from
    ``bezier_ik_resolve_main_ik_list`` (bezier CV mains — ``controlIKBase`` / mids / ``controlIK``).
    Hips/head keep ``rigNull.controlIKBase`` / ``controlIK`` (chain CVs are separate on hips).
    """
    if not mRigNull:
        return None, None
    if mBlock and mBlock.getEnumValueString('ikSetup') == 'bezier':
        str_ik_base = mBlock.getEnumValueString('ikBase') or ''
        if str_ik_base not in ('hips', 'head'):
            ml_mains = bezier_ik_resolve_main_ik_list(mRigNull, ml_ik_mid_controls)
            if ml_mains:
                return ml_mains[0], ml_mains[-1]
    return (
        mRigNull.getMessageAsMeta('controlIKBase'),
        mRigNull.getMessageAsMeta('controlIK'))


def segment_ik_module_follow_end_control(m_rig_null, m_block=None, ml_ik_mid_controls=None):
    """
    Module end IK anim control for segment ``rig_frame`` follow (``rigNull.controlIK``).

    Separate from ``bezierIKChainEnd`` CV mains — hips bezier uses both; this path
    parents follow dups and ``followIK`` on the IK end control only.
    """
    if not m_rig_null:
        return None
    _start, m_end = segment_bezier_ik_module_start_end_controls(
        m_rig_null, ml_ik_mid_controls, m_block)
    return m_end or m_rig_null.getMessageAsMeta('controlIK')


def segment_ik_module_follow_base_control(m_rig_null):
    """Module base IK anim control for segment ``rig_frame`` follow (``rigNull.controlIKBase``)."""
    if not m_rig_null:
        return None
    return m_rig_null.getMessageAsMeta('controlIKBase')


def segment_ik_spline_orient_follow_setup(m_skin_joint,
                                          m_spline_span_joint,
                                          m_follow_influence,
                                          str_attr='followIK',
                                          f_default=1.0,
                                          b_start=False,
                                          b_spline_control=True):
    """
    Spline IK orient follow on a skin joint (tip or root).

    ``followIK`` / ``followEnd`` driver: **0** = solver span orient, **1** = follow
    the influence transform hierarchy (swapped ``blendChainsBy`` chain order).

    ``b_spline_control`` False: orient source is the follow influence (no
    ``_splineControl`` / ``_splineControlStart`` dup). Segment ``ikSetup=bezier``.
    """
    m_skin = cgmMeta.validateObjArg(m_skin_joint, 'cgmObject', noneValid=False)
    m_span = cgmMeta.validateObjArg(m_spline_span_joint, 'cgmObject', noneValid=False)
    m_infl = cgmMeta.validateObjArg(m_follow_influence, 'cgmObject', noneValid=False)

    mc.pointConstraint([m_span.mNode], m_skin.mNode, maintainOffset=True)
    m_spline_control = None
    if b_spline_control:
        m_spline_control = m_skin.doDuplicate()
        if b_start:
            m_spline_control.rename('{0}_splineControlStart'.format(m_skin.p_nameBase))
        else:
            m_spline_control.rename('{0}_splineControl'.format(m_skin.p_nameBase))
        m_spline_control.p_parent = m_infl
        m_orient_source = m_spline_control
    else:
        m_orient_source = m_infl

    m_plug_follow = cgmMeta.cgmAttr(
        m_infl.mNode, str_attr, attrType='float', lock=False,
        keyable=True, defaultValue=f_default)
    m_plug_follow.p_value = f_default
    ATTR.set_default(m_infl.mNode, str_attr, f_default)

    log.info(cgmGEN.logString_msg(
        'segment_ik_spline_orient_follow_setup',
        '{0} on {1} | skin:{2} span:{3} splineControl:{4}'.format(
            str_attr, m_infl.p_nameShort, m_skin.p_nameShort, m_span.p_nameShort,
            bool(b_spline_control))))

    RIGCONSTRAINT.blendChainsBy(
        m_orient_source, m_span, m_skin,
        driver=m_plug_follow.p_combinedName,
        l_constraints=['orient'])
    return {
        'mSplineControl': m_spline_control,
        'mPlug_follow': m_plug_follow,
    }


def segment_ik_base_orient_follow_setup(m_segment,
                                        m_ik_pelvis,
                                        m_ik_base_control,
                                        str_attr='followIK',
                                        f_default=1.0,
                                        b_spline_control=True):
    """
    Hips ``rig_frame``: ``followIK`` orient on ``*_ikOrientFrame``; ``ml_ikUse[0]`` unchanged.

    ``m_segment`` — segment block build instance (``self`` in ``rig_frame``); sets
    ``m_segment.ml_ikBlendUse[0]`` to ``*_ikOrientFrame`` for FK/IK blend.
    ``m_ik_pelvis`` — ``ml_ikJoints[0]`` / spline IK pelvis.
    ``m_ik_base_control`` — ``rigNull.controlIKBase``.

    Builds ``{pelvis}_ikOrientFrame`` under pelvis. ``b_spline_control`` True also
    builds ``{pelvis}_splineControlStart`` under IK base (spline ``ikSetup``).
    Bezier passes False and uses ``controlIKBase`` as the orient source.
    ``blendChainsBy``: followIK **0** = orient source, **1** = ik pelvis;
    orient constraint on ``*_ikOrientFrame``.
    """
    if not m_segment or not getattr(m_segment, 'ml_ikBlendUse', None):
        raise ValueError(
            'segment_ik_base_orient_follow_setup requires m_segment.ml_ikBlendUse '
            '(copy of ikJoints from rig_frame)')

    m_ik_pelvis = cgmMeta.validateObjArg(m_ik_pelvis, 'cgmObject', noneValid=False)
    m_ik_base_control = cgmMeta.validateObjArg(
        m_ik_base_control, 'cgmObject', noneValid=False)

    m_ik_orient_frame = m_ik_pelvis.doDuplicate(po=True, ic=False)
    m_ik_orient_frame.rename(
        '{0}_ikOrientFrame'.format(m_ik_pelvis.p_nameBase))
    m_ik_orient_frame.p_parent = m_ik_pelvis

    m_orient_follow_joint = None
    if b_spline_control:
        m_orient_follow_joint = m_ik_pelvis.doDuplicate(po=True, ic=False)
        m_orient_follow_joint.rename(
            '{0}_splineControlStart'.format(m_ik_pelvis.p_nameBase))
        m_orient_follow_joint.p_parent = m_ik_base_control
        m_orient_source = m_orient_follow_joint
    else:
        m_orient_source = m_ik_base_control

    m_plug_follow = cgmMeta.cgmAttr(
        m_ik_base_control.mNode, str_attr, attrType='float', lock=False,
        keyable=True, defaultValue=f_default)
    m_plug_follow.p_value = f_default
    ATTR.set_default(m_ik_base_control.mNode, str_attr, f_default)

    log.info(cgmGEN.logString_msg(
        'segment_ik_base_orient_follow_setup',
        '{0} on {1} | ikOrientFrame:{2} orientFollow:{3} ikPelvis:{4} splineControl:{5}'.format(
            str_attr, m_ik_base_control.p_nameShort,
            m_ik_orient_frame.p_nameShort,
            m_orient_follow_joint.p_nameShort if m_orient_follow_joint else None,
            m_ik_pelvis.p_nameShort,
            bool(b_spline_control))))

    mc.pointConstraint(
        [m_ik_pelvis.mNode], m_ik_orient_frame.mNode, maintainOffset=True)
    RIGCONSTRAINT.blendChainsBy(
        m_orient_source,
        m_ik_pelvis,
        m_ik_orient_frame,
        driver=m_plug_follow.p_combinedName,
        l_constraints=['orient'])

    # ml_ikBlendUse[0] becomes the orient-only frame for point/orient; ml_ikScaleUse[0] is left
    # pointing at m_ik_pelvis (the frame's parent) since the frame's .scale is never driven.
    m_segment.ml_ikBlendUse[0] = m_ik_orient_frame


def segment_ik_end_orient_follow_setup(m_segment,
                                       m_ik_module_end,
                                       m_ik_end_control,
                                       str_attr='followIK',
                                       f_default=1.0,
                                       b_spline_control=True):
    """
    Module end ``rig_frame`` when ``buildEnd=dag``: orient follow on ``*_ikOrientFrame``,
    same pattern as ``segment_ik_base_orient_follow_setup`` (not direct ik joint orient).

    ``m_ik_module_end`` — module-end ik joint (parent of appended ikEnd when ``b_ikNeedEnd``).
    ``m_ik_end_control`` — end IK anim control (``followIK`` driver).
    Updates ``m_segment.ml_ikBlendUse`` at the module-end index to the orient frame.
    """
    if not m_segment or not getattr(m_segment, 'ml_ikBlendUse', None):
        raise ValueError(
            'segment_ik_end_orient_follow_setup requires m_segment.ml_ikBlendUse '
            '(copy of ikJoints from rig_frame)')

    m_end = cgmMeta.validateObjArg(m_ik_module_end, 'cgmObject', noneValid=False)
    m_ctrl = cgmMeta.validateObjArg(m_ik_end_control, 'cgmObject', noneValid=False)

    m_ik_orient_frame = m_end.doDuplicate(po=True, ic=False)
    m_ik_orient_frame.rename('{0}_ikOrientFrame'.format(m_end.p_nameBase))
    m_ik_orient_frame.p_parent = m_end

    m_orient_follow_joint = None
    if b_spline_control:
        m_orient_follow_joint = m_end.doDuplicate(po=True, ic=False)
        m_orient_follow_joint.rename('{0}_splineControl'.format(m_end.p_nameBase))
        m_orient_follow_joint.p_parent = m_ctrl
        m_orient_source = m_orient_follow_joint
    else:
        m_orient_source = m_ctrl

    m_plug_follow = cgmMeta.cgmAttr(
        m_ctrl.mNode, str_attr, attrType='float', lock=False,
        keyable=True, defaultValue=f_default)
    m_plug_follow.p_value = f_default
    ATTR.set_default(m_ctrl.mNode, str_attr, f_default)

    log.info(cgmGEN.logString_msg(
        'segment_ik_end_orient_follow_setup',
        '{0} on {1} | ikOrientFrame:{2} orientFollow:{3} moduleEnd:{4} splineControl:{5}'.format(
            str_attr, m_ctrl.p_nameShort,
            m_ik_orient_frame.p_nameShort,
            m_orient_follow_joint.p_nameShort if m_orient_follow_joint else None,
            m_end.p_nameShort,
            bool(b_spline_control))))

    mc.pointConstraint(
        [m_end.mNode], m_ik_orient_frame.mNode, maintainOffset=True)
    RIGCONSTRAINT.blendChainsBy(
        m_orient_source,
        m_end,
        m_ik_orient_frame,
        driver=m_plug_follow.p_combinedName,
        l_constraints=['orient'])

    _i_blend = None
    for _i, _m in enumerate(m_segment.ml_ikBlendUse):
        if _m.mNode == m_end.mNode:
            _i_blend = _i
            break
    if _i_blend is None:
        log.warning(cgmGEN.logString_msg(
            'segment_ik_end_orient_follow_setup',
            'module end not in ml_ikBlendUse; skip blend list update | {0}'.format(
                m_end.p_nameShort)))
    else:
        # ml_ikBlendUse[idx] becomes the orient-only frame for point/orient; ml_ikScaleUse[idx]
        # is left pointing at m_end (the frame's parent) since the frame's .scale is never driven.
        m_segment.ml_ikBlendUse[_i_blend] = m_ik_orient_frame

    return {
        'mIkOrientFrame': m_ik_orient_frame,
        'mOrientFollowJoint': m_orient_follow_joint,
        'mPlug_follow': m_plug_follow,
    }


def block_uses_bezier_module_ik(mBlock, str_ik_attr='ikSetup'):
    """
    Module IK spline is bezier on ``str_ik_attr``.

    Segment passes ``ikSetup`` (default); Head passes ``neckIK``.
    """
    if not mBlock:
        return False
    return mBlock.getEnumValueString(str_ik_attr) == 'bezier'


def segment_bezier_ik_module_chain_volume_squash(mBlock, str_segment_type,
                                                  str_ik_attr='ikSetup'):
    """
    Full volume squash on module **ikJoints** in ``rig_frame`` ``bezier_spline_stretch``.

    ``segmentType=parent`` only. Other segment types: IK gets translate stretch only;
    **segmentJoints** / ribbon own block ``segmentStretchBy`` and volume squash.
    """
    if not block_uses_bezier_module_ik(mBlock, str_ik_attr):
        return False
    return str_segment_type == 'parent'


def segment_bezier_module_ik_spline_stretch_profile(
        self, mBlock, str_segment_type, d_squash_stretch=None, str_ik_attr='ikSetup'):
    """
    ``bezier_spline_stretch`` options for module **ik** chain in ``rig_frame``.

    **parent** — block ``segmentStretchBy``, measure, volume squash.
    **Other segmentType** — ``translate`` + arcLength only (no volume on ikJoints).
    ``str_ik_attr`` — block enum holding the IK mode: ``ikSetup`` (Segment) / ``neckIK`` (Head).
    """
    _str_aim = bezier_ik_stretch_aim_axis(self)
    if str_segment_type == 'parent':
        _squash_main = segment_bezier_ik_module_chain_stretch_squash_measure(
            mBlock, str_segment_type, d_squash_stretch, str_ik_attr)
        return {
            'aimAxis': _str_aim,
            'stretchBy': self.str_segmentStretchBy,
            'squashStretchMain': _squash_main,
            'extraSquashControl': mBlock.squashExtraControl,
            'applyVolumeSquash': True,
            'settingsSquashDefault': 1.0,
            'ikVolumeSquash': True,
        }
    return {
        'aimAxis': _str_aim,
        'stretchBy': 'translate',
        'squashStretchMain': 'arcLength',
        'extraSquashControl': False,
        'applyVolumeSquash': False,
        'settingsSquashDefault': 0.0,
        'ikVolumeSquash': False,
    }


def segment_bezier_ik_module_chain_stretch_squash_measure(
        mBlock, str_segment_type, d_squash_share=None, str_ik_attr='ikSetup'):
    """
    ``squashStretchMain`` for module **ik** ``bezier_spline_stretch``.

    Non-**parent** segment types always use **arcLength** (no pointDist POCI on IK).
    **parent** uses block ``squashMeasure`` / shared squash kwargs.
    """
    if not segment_bezier_ik_module_chain_volume_squash(
            mBlock, str_segment_type, str_ik_attr):
        return 'arcLength'
    _squash_main = (
        (d_squash_share or {}).get('squashStretchMain') or 'arcLength')
    if mBlock and mBlock.squashMeasure:
        return mBlock.getEnumValueString('squashMeasure') or _squash_main
    return _squash_main


def segment_bezier_uses_module_ik_curve(mBlock):
    """segmentType=bezier + ikSetup=bezier: segment deform shares module bezierIKCurve."""
    if not mBlock:
        return False
    if mBlock.getEnumValueString('ikSetup') != 'bezier':
        return False
    if mBlock.getEnumValueString('segmentType') != 'bezier':
        return False
    return True


def bezier_ik_resolve_main_ik_list(mRigNull, ml_ik_mid_controls=None):
    """
    Bezier CV mains for wire / subs / pickwalk.
    Hips layout: bezierIKChainStart/End on FK chain ends; else controlIKBase/mids/controlIK.
    """
    if not mRigNull:
        return []
    m_chain_start = mRigNull.getMessageAsMeta('bezierIKChainStart')
    m_chain_end = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    if m_chain_start and m_chain_end:
        ml_mid = (
            ml_ik_mid_controls
            if ml_ik_mid_controls is not None
            else bezier_ik_mid_controls_from_rigNull(mRigNull))
        ml_out = [m_chain_start]
        if ml_mid:
            ml_out.extend(ml_mid)
        ml_out.append(m_chain_end)
        return ml_out
    m_base = mRigNull.getMessageAsMeta('controlIKBase')
    ml_mid = (
        ml_ik_mid_controls
        if ml_ik_mid_controls is not None
        else bezier_ik_mid_controls_from_rigNull(mRigNull))
    m_end = mRigNull.getMessageAsMeta('controlIK')
    return bezier_ik_bezier_main_ik_list(m_base, ml_mid, m_end)


def bezier_ik_main_ik_list_from_rigNull(mRigNull):
    """Base + mid + end mains from rigNull only (verify / pickwalk)."""
    return bezier_ik_resolve_main_ik_list(mRigNull)


def bezier_ik_slot_msglist_attr(str_slot):
    """rigNull msgList attr for subs in a main slot (base | midN | end)."""
    if str_slot == 'base':
        return 'bezierIKSubsBase'
    if str_slot == 'end':
        return 'bezierIKSubsEnd'
    if str_slot.startswith('mid'):
        return 'bezierIKSubs{0}'.format(str_slot.capitalize())
    return 'bezierIKSubs_{0}'.format(str_slot)


BEZIER_IK_MAIN_SUB_MSGLIST = 'bezierIKSubs'
BEZIER_IK_AGGREGATE_MSGLIST_SEGMENT = 'controlsIK'
BEZIER_IK_AGGREGATE_MSGLIST_LIMB = 'controlsSegmentBezier'
BEZIER_IK_AGGREGATE_MSGLIST_NECK = 'controlsNeckBezier'


def _bezier_ik_pickwalk_dag(mObj):
    """Pickwalk targets: registered bezier IK anim DAGs (not track curves)."""
    try:
        if not mObj or not mc.objExists(mObj.mNode):
            return False
    except Exception:
        return False
    if not mc.objectType(mObj.mNode, isAType='transform'):
        return False
    if 'bezierSubTrack' in mObj.mNode:
        return False
    if mc.attributeQuery('cgmTypeModifier', node=mObj.mNode, exists=True):
        _mod = ATTR.get(mObj.mNode, 'cgmTypeModifier')
        if _mod and 'track' in str(_mod).lower():
            return False
        if _mod in ('ikBezier', 'ikBezierSub'):
            return True
    if mc.attributeQuery('cgmType', node=mObj.mNode, exists=True):
        _type = str(ATTR.get(mObj.mNode, 'cgmType') or '')
        if _type == 'handle':
            return True
        if _type == 'controlAnim':
            if mc.attributeQuery('mClass', node=mObj.mNode, exists=True):
                _mclass = str(ATTR.get(mObj.mNode, 'mClass') or '')
                if _mclass and 'cgmControl' in _mclass:
                    return True
            return False
        return False
    return True


def bezier_ik_rignull_has_bezier_ik_data(mRigNull):
    """Scene/rigNull signals bezier IK without block attrs."""
    if not mRigNull:
        return False
    if mRigNull.getMessage('bezierIKDriverCurve'):
        return True
    if mRigNull.msgList_get('bezierIKSubControls'):
        return True
    for mMain in bezier_ik_main_ik_list_from_rigNull(mRigNull):
        if mMain and mMain.msgList_get(BEZIER_IK_MAIN_SUB_MSGLIST):
            return True
    return False


def bezier_ik_filter_pickwalk_dags(ml_pickwalk, ml_mains=None):
    """Filter pickwalk list to anim DAGs; never drop known main anchors."""
    set_main = {m.p_nameLong for m in (ml_mains or []) if m}
    ml_dags = []
    for mObj in ml_pickwalk or []:
        if not mObj:
            continue
        if mObj.p_nameLong in set_main or _bezier_ik_pickwalk_dag(mObj):
            ml_dags.append(mObj)
    if not ml_dags and ml_pickwalk:
        log.warning(
            'bezier_ik_filter_pickwalk_dags | filter dropped all {0} targets; using unfiltered list'.format(
                len(ml_pickwalk)))
        ml_dags = list(ml_pickwalk)
    return ml_dags


def controller_getDat_limb_segment_handles_lane(mRigNull):
    """
    Read-only segmentHandles lane for limb modules (controller_verify).
    Roll handleJoints + controlSegMidIK interleave; append controlsSegmentBezier when built.
    Does not repair or write rigNull — use rig_controls / bezier_ik_ensure_aggregate_ik_msglist.
    """
    ml_use = []
    ml_handles = mRigNull.msgList_get('handleJoints')
    ml_mid = mRigNull.msgList_get('controlSegMidIK')
    if ml_handles:
        for i, mObj in enumerate(ml_handles):
            ml_use.append(mObj)
            if ml_mid:
                try:
                    ml_use.append(ml_mid[i])
                except Exception:
                    pass
    return controller_getDat_ik_merge_bezier_msglist(
        ml_use, mRigNull, str_msglist=BEZIER_IK_AGGREGATE_MSGLIST_LIMB)


def controller_getDat_segment_handles_lane(mRigNull):
    """
    Read-only segmentHandles lane for segment modules (controller_verify).
    handleJoints, then append build-time pickwalk from controlsIK (module ikSetup=bezier)
    and controlsSegmentBezier (segmentType=bezier deform CVs). Read-only — no repair.
    """
    ml_lane = list(mRigNull.msgList_get('handleJoints') or [])
    ml_lane = controller_getDat_ik_merge_bezier_msglist(
        ml_lane, mRigNull, str_msglist=BEZIER_IK_AGGREGATE_MSGLIST_SEGMENT)
    ml_lane = controller_getDat_ik_merge_bezier_msglist(
        ml_lane, mRigNull, str_msglist=BEZIER_IK_AGGREGATE_MSGLIST_LIMB)
    return ml_lane


def bezier_ik_ensure_aggregate_ik_msglist(mRigNull, str_tag=BEZIER_IK_AGGREGATE_MSGLIST_SEGMENT):
    """
    Repair ordered IK pickwalk msgList on rigNull from mains/subs (explicit repair / tooling).
    Not for controller_getDat — that path must stay read-only. No-op when list exists,
    referenced, or no bezier data.
    """
    if not mRigNull:
        return []
    try:
        if mRigNull.isReferenced():
            return mRigNull.msgList_get(str_tag) or []
    except Exception:
        pass
    ml_existing = mRigNull.msgList_get(str_tag) or []
    if ml_existing:
        return ml_existing
    if not bezier_ik_rignull_has_bezier_ik_data(mRigNull):
        return []
    bezier_ik_connect_main_sub_msglists(mRigNull, None)
    ml_mains = bezier_ik_main_ik_list_from_rigNull(mRigNull)
    ml_pickwalk = bezier_ik_pickwalk_controls(mRigNull)
    ml_dags = bezier_ik_filter_pickwalk_dags(ml_pickwalk, ml_mains)
    if ml_dags:
        mRigNull.msgList_connect(str_tag, [mObj.mNode for mObj in ml_dags])
    return ml_dags


def bezier_ik_subs_pickwalk_order_for_anchor(i_main, int_last, ml_subs):
    """Per-main bezierIKSubs msgList order (subs only, not including main)."""
    ml_back, ml_fwd = bezier_ik_subs_split_by_modifier(ml_subs)
    if i_main == 0:
        return list(ml_fwd)
    if i_main == int_last:
        return list(ml_back)
    return list(ml_back) + list(ml_fwd)


def bezier_ik_subs_for_main_pickwalk(
        mMain, ml_mains, md_subs_by_slot, m_base=None, m_end=None, slot_key_fn=None):
    """
    Subs list for pickwalk append: prefer md_subs_by_slot / rig_shapes (complete back+forward on mids).
    Fall back to bezierIKSubs on main. Merge slot + main when both exist (shared roll joints).
    """
    if slot_key_fn:
        str_slot = slot_key_fn(mMain, ml_mains)
    else:
        str_slot = rig_shapes_bezier_main_slot_key(mMain, ml_mains, m_base, m_end)
    ml_slot = (md_subs_by_slot or {}).get(str_slot) or []
    ml_on_main = mMain.msgList_get(BEZIER_IK_MAIN_SUB_MSGLIST) or []
    if not ml_slot and not ml_on_main:
        return []
    if not ml_on_main:
        return list(ml_slot)
    if not ml_slot:
        return list(ml_on_main)
    ml_combined = list(ml_slot)
    set_long = {m.p_nameLong for m in ml_combined}
    for m in ml_on_main:
        if m.p_nameLong not in set_long:
            ml_combined.append(m)
            set_long.add(m.p_nameLong)
    return ml_combined


def bezier_ik_pickwalk_append_main_index(ml_out, i_main, int_last, mMain, ml_subs):
    """
    Append one main anchor to aggregate IK pickwalk:
    base + forward; mid back + main + forward; end back + end main.
    """
    ml_back, ml_fwd = bezier_ik_subs_split_by_modifier(ml_subs or [])
    if i_main == 0:
        ml_out.append(mMain)
        ml_out.extend(ml_fwd)
    elif i_main == int_last:
        ml_out.extend(ml_back)
        ml_out.append(mMain)
    else:
        ml_out.extend(ml_back)
        ml_out.append(mMain)
        ml_out.extend(ml_fwd)


def bezier_ik_connect_main_sub_msglists_for_mains(
        ml_mains, md_subs_by_slot, m_control_ik_base=None, m_control_ik_end=None):
    """Per-section or single-chain: each main DAG gets ordered bezierIKSubs."""
    if not ml_mains:
        return
    m_base = m_control_ik_base or ml_mains[0]
    m_end = m_control_ik_end or ml_mains[-1]
    int_last = len(ml_mains) - 1
    for i, mMain in enumerate(ml_mains):
        str_slot = rig_shapes_bezier_main_slot_key(
            mMain, ml_mains, m_base, m_end)
        ml_subs = (md_subs_by_slot or {}).get(str_slot) or []
        if not ml_subs:
            continue
        # This section's slot only. Do not merge bezierIKSubs already on the main.
        # Pickwalk reads both; rewriting the main's list is rig data, not wiring.
        ml_ordered = bezier_ik_subs_pickwalk_order_for_anchor(
            i, int_last, ml_subs)
        ml_ordered = [m for m in ml_ordered if _bezier_ik_pickwalk_dag(m)]
        if ml_ordered:
            mMain.msgList_connect(
                BEZIER_IK_MAIN_SUB_MSGLIST,
                [mObj.mNode for mObj in ml_ordered])


def bezier_ik_connect_main_sub_msglists(mRigNull, md_subs_by_slot):
    """
    Each main bezier IK DAG owns bezierIKSubs msgList (ordered subs) at rig_controls build.
    """
    m_base = mRigNull.getMessageAsMeta('bezierIKChainStart')
    if not m_base:
        m_base = mRigNull.getMessageAsMeta('controlIKBase')
    m_end = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    if not m_end:
        m_end = mRigNull.getMessageAsMeta('controlIK')
    ml_mains = bezier_ik_resolve_main_ik_list(mRigNull)
    bezier_ik_connect_main_sub_msglists_for_mains(
        ml_mains, md_subs_by_slot, m_base, m_end)


def controller_getDat_ik_merge_bezier_msglist(ml_ik, mRigNull,
                                              str_msglist='controlsIK'):
    """
    Keep legacy controller_getDat checkList entries; append built pickwalk order
    from rigNull msgList (dedupe by long name).
    """
    ml_built = mRigNull.msgList_get(str_msglist) or []
    if not ml_built:
        return list(ml_ik or [])
    set_built = {m.p_nameLong for m in ml_built}
    ml_out = [m for m in (ml_ik or []) if m.p_nameLong not in set_built]
    ml_out.extend(ml_built)
    return ml_out


def bezier_ik_rig_controls_build_controls_ik(
        mRigNull,
        md_subs_by_slot=None,
        m_neck_root=None,
        str_aggregate_msglist=BEZIER_IK_AGGREGATE_MSGLIST_SEGMENT):
    """
    Build ordered bezier IK pickwalk on rigNull (controlsIK / controlsNeckBezier / …)
    + flat bezierIKSubControls. Call after MODULECONTROL.register + reinit.
    """
    bezier_ik_connect_main_sub_msglists(mRigNull, md_subs_by_slot)

    ml_mains = bezier_ik_resolve_main_ik_list(mRigNull)

    ml_pickwalk = bezier_ik_pickwalk_controls(mRigNull)
    if m_neck_root and _bezier_ik_pickwalk_dag(m_neck_root):
        ml_pickwalk = [m_neck_root] + list(ml_pickwalk)

    ml_dags = bezier_ik_filter_pickwalk_dags(ml_pickwalk, ml_mains)
    if ml_dags:
        mRigNull.msgList_connect(
            str_aggregate_msglist,
            [mObj.mNode for mObj in ml_dags])

    set_main_longs = {m.p_nameLong for m in ml_mains if m}
    if m_neck_root:
        set_main_longs.add(m_neck_root.p_nameLong)
    ml_subs_flat = [
        m for m in ml_dags if m.p_nameLong not in set_main_longs]
    if ml_subs_flat:
        mRigNull.msgList_connect(
            'bezierIKSubControls',
            [mObj.mNode for mObj in ml_subs_flat])
    return ml_dags


def bezier_ik_subs_split_by_modifier(ml_subs):
    ml_back, ml_fwd = [], []
    for mSub in ml_subs or []:
        _name_mod = None
        if mc.attributeQuery('cgmNameModifier', node=mSub.mNode, exists=True):
            _name_mod = ATTR.get(mSub.mNode, 'cgmNameModifier')
        if _name_mod == 'back':
            ml_back.append(mSub)
        elif _name_mod == 'forward':
            ml_fwd.append(mSub)
    return ml_back, ml_fwd


def bezier_ik_pickwalk_controls(mRigNull, md_subs_by_slot=None):
    """
    IK pickwalk order along the bezier chain:
    base, base_forward, mid1_back, mid1, mid1_forward, …, end_back, end.
    """
    mBase = mRigNull.getMessageAsMeta('bezierIKChainStart')
    if not mBase:
        mBase = mRigNull.getMessageAsMeta('controlIKBase')
    mEnd = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    if not mEnd:
        mEnd = mRigNull.getMessageAsMeta('controlIK')
    ml_mains = bezier_ik_resolve_main_ik_list(mRigNull)
    if not ml_mains:
        return []

    md_subs = dict(md_subs_by_slot or {})
    if not md_subs:
        for mMain in ml_mains:
            str_slot = rig_shapes_bezier_main_slot_key(mMain, ml_mains, mBase, mEnd)
            str_attr = bezier_ik_slot_msglist_attr(str_slot)
            if mRigNull.msgList_exists(str_attr):
                md_subs[str_slot] = mRigNull.msgList_get(str_attr) or []

    ml_out = []
    int_last = len(ml_mains) - 1
    for i, mMain in enumerate(ml_mains):
        ml_subs = bezier_ik_subs_for_main_pickwalk(
            mMain, ml_mains, md_subs, m_base=mBase, m_end=mEnd)
        bezier_ik_pickwalk_append_main_index(ml_out, i, int_last, mMain, ml_subs)
    return ml_out


def bezier_ik_reinit_session_meta(self):
    """Re-wrap bezier IK session meta after MODULECONTROL.register."""
    def _reinit(ml_handles):
        ml_out = []
        for mObj in ml_handles or []:
            if not mObj:
                continue
            mFresh = cgmMeta.reinitializeMetaClass(mObj)
            ml_out.append(mFresh if mFresh else mObj)
        return ml_out

    self.ml_bezierIKSubControls = _reinit(self.ml_bezierIKSubControls)
    self.ml_bezierIKTrackCurves = _reinit(self.ml_bezierIKTrackCurves)
    md_subs = {}
    for str_slot, ml_subs in (self.md_bezierIKSubsBySlot or {}).items():
        md_subs[str_slot] = _reinit(ml_subs)
    self.md_bezierIKSubsBySlot = md_subs


def bezier_prerig_tangents_get(mBlock, int_anchor_count):
    """
    Module prerig tangents (bezierPrerigHandles) in curve order: start out, mid in, mid out, ..., end in.

    For main i: back sub = index 2i-1, forward sub = index 2i.
    Returns [] when the bezier is not authored in prerig or the count doesn't match the mains.
    """
    _str_func = 'bezier_prerig_tangents_get'
    if not block_bezier_prerig_curve_active(mBlock):
        return []
    mPrerigNull = mBlock.getMessageAsMeta('prerigNull')
    if not mPrerigNull:
        return []
    ml_tangents = mPrerigNull.msgList_get('bezierPrerigHandles') or []
    int_expected = 2 * (int_anchor_count - 1)
    if len(ml_tangents) != int_expected:
        log.warning(cgmGEN.logString_msg(
            _str_func, 'tangents={0}, mains need {1} | subs keep main orientation'.format(
                len(ml_tangents), int_expected)))
        return []
    return ml_tangents


def rig_shapes_bezier_sub_cast_origin(self, mSub, str_meshShape, pos_chain):
    """
    World position a sub's half-sphere rays start from. Only the cast moves, never mSub.

    Starts at mSub (on its prerig sphere). If a cross side misses there, pos_chain (the 1/3
    chord point) slid along mSub's aim axis to the sphere's level is used when it hits more
    sides. The start is then re-centred like the main cube cast. mSub's position if all miss.
    """
    _str_func = 'rig_shapes_bezier_sub_cast_origin'
    str_orientation = self.d_orientation['str']
    str_cross = str_orientation[1:3]
    pos_sub = mSub.p_position

    pos_start, str_source = pos_sub, 'sphere'
    d_sides = _bezier_cast_cross_sides(mSub, str_meshShape, str_cross, pos_sub)
    if None in d_sides.values():
        v_aim = MATH.get_obj_vector(mSub.mNode, str_orientation[0] + '+')
        f_along = MATH.dotproduct([s - c for s, c in zip(pos_sub, pos_chain)], v_aim)
        pos_level = list(DIST.get_pos_by_vec_dist(pos_chain, v_aim, f_along))
        d_level = _bezier_cast_cross_sides(mSub, str_meshShape, str_cross, pos_level)
        if list(d_level.values()).count(None) < list(d_sides.values()).count(None):
            pos_start, str_source = pos_level, 'chain point'

    pos_origin, str_recentred, l_outliers = pos_sub, 'no', []
    d_cast = _bezier_cast_recentre(mSub, str_meshShape, str_cross, pos_start)
    if d_cast:
        pos_origin = d_cast['pos_origin']
        d_sides = d_cast['d_sides']
        str_recentred = d_cast['recentred']
        l_outliers = d_cast['outliers']
    else:
        str_source = 'none'

    l_sides = []
    for k, v in d_sides.items():
        str_side = 'miss' if v is None else '{0:.3f}'.format(v)
        if k in l_outliers:
            str_side += ' dropped (outlier)'
        l_sides.append('{0}: {1}'.format(k, str_side))
    log.info(cgmGEN.logString_msg(
        _str_func, 'sub: {0} | pos: {1} | cast origin: {2} | from: {3} | recentred: {4} | {5}'.format(
            mSub.p_nameShort, [round(v, 3) for v in pos_sub], [round(v, 3) for v in pos_origin],
            str_source, str_recentred, ' | '.join(l_sides))))
    return pos_origin


def rig_shapes_bezier_ik_subs(self, ml_fkShapes, ml_fkCastTargets, mHandleFactory):
    """Bezier tangent sub-handles (ikBezierSub) for rig_shapes; rig_controls registers later."""
    mRigNull = self.mRigNull
    mBlock = self.mBlock
    self.ml_bezierIKSubControls = []
    self.ml_bezierIKTrackCurves = []
    self.md_bezierIKSubsBySlot = {}

    mControlIK = mRigNull.getMessageAsMeta('controlIK')
    mControlIKBase = mRigNull.getMessageAsMeta('controlIKBase')
    m_slot_base = mRigNull.getMessageAsMeta('bezierIKChainStart') or mControlIKBase
    m_slot_end = mRigNull.getMessageAsMeta('bezierIKChainEnd') or mControlIK

    ml_bezierMainIK = bezier_ik_resolve_main_ik_list(
        mRigNull, self.ml_ikMidControls)

    if len(ml_bezierMainIK) < 2:
        return

    if not ml_fkShapes:
        log.warning(cgmGEN.logString_msg(
            'rig_shapes_bezier_ik_subs', 'skip | missing fk shapes'))
        return

    str_shape_mode = block_ik_bezier_control_shape(mBlock)
    offset = getattr(self, 'v_offset', None)
    aim_vector = (
        rig_shapes_bezier_cast_aim_vector(self)
        if str_shape_mode == 'segmentHandle' else None)
    ml_spacing_chain = rig_shapes_bezier_module_joint_spacing_chain(mRigNull)
    ml_tangents = bezier_prerig_tangents_get(mBlock, len(ml_bezierMainIK))

    f_mainIkScale = 1.2
    f_subScale = f_mainIkScale
    f_sphereWarnAngle = 45.0  # halfway to sideways: a bent chain stays under this, a mis-aimed sphere does not

    mCastMesh = None
    str_meshShape = None
    try:
        if str_shape_mode == 'segmentHandle' and ml_tangents:
            mCastMesh = mBlock.atUtils('get_castMesh', True)
            if mCastMesh:
                str_meshShape = mCastMesh.getShapes()[0]
            else:
                log.warning(cgmGEN.logString_msg('rig_shapes_bezier_ik_subs', 'no cast mesh'))

        for i, mMain in enumerate(ml_bezierMainIK):
            v_main = mMain.p_position
            l_sub_defs = []
            if i == 0:
                l_sub_defs.append(('forward', ml_bezierMainIK[i + 1].p_position))
            elif i == len(ml_bezierMainIK) - 1:
                l_sub_defs.append(('back', ml_bezierMainIK[i - 1].p_position))
            else:
                l_sub_defs.append(('back', ml_bezierMainIK[i - 1].p_position))
                l_sub_defs.append(('forward', ml_bezierMainIK[i + 1].p_position))

            fk_idx = rig_shapes_bezier_main_fk_idx(
                self, mMain, mRigNull, mBlock, ml_fkCastTargets, ml_fkShapes,
                mControlIK, mControlIKBase)
            ml_subs = []

            for str_nameMod, v_neighbor in l_sub_defs:
                mSub = mMain.doCreateAt(setClass=True)
                pos_chain = rig_shapes_bezier_sub_pos(v_main, v_neighbor)
                mSub.p_position = pos_chain
                mSub.doCopyNameTagsFromObject(
                    mMain.mNode,
                    ignore=['cgmType', 'cgmTypeModifier', 'cgmNameModifier', 'cgmAlias'])
                mSub.doStore('cgmTypeModifier', 'ikBezierSub')
                mSub.doStore('cgmNameModifier', str_nameMod)
                mSub.doStore('cgmType', 'handle')
                mSub.doName()

                # World position and orientation of the matching prerig sphere; without one the chain point and main's stay.
                # rig_frame later moves the sub to its curve point (the sphere): a shape built anywhere else is carried off the mesh.
                # Before shaping, so the cast follows it and rig_controls groups it out of the control's values.
                mTangent = None
                if ml_tangents:
                    mTangent = ml_tangents[(i * 2) - 1 if str_nameMod == 'back' else i * 2]
                    mSub.doSnapTo(mTangent.mNode)

                    # Warn only: the sphere is the artist's to aim.
                    pos_from, pos_to = ((v_neighbor, v_main) if str_nameMod == 'back'
                                        else (v_main, v_neighbor))
                    v_sphereAim = MATH.get_obj_vector(mTangent.mNode, 'z+')
                    f_angle = MATH.angleBetween(
                        pos_from, pos_to, [p + v for p, v in zip(pos_to, v_sphereAim)])
                    if f_angle > f_sphereWarnAngle:
                        log.warning(cgmGEN.logString_msg(
                            'rig_shapes_bezier_ik_subs',
                            'sub: {0} | sphere: {1} | sphere z+ is {2:.1f} deg off the chain | sub still '
                            'matched the sphere | rotate the sphere by hand or rebuild prerig'.format(
                                mSub.p_nameShort, mTangent.p_nameShort, f_angle)))
                log.info(cgmGEN.logString_msg(
                    'rig_shapes_bezier_ik_subs', 'sub: {0} | tangent: {1} | {2}'.format(
                        mSub.p_nameShort,
                        mTangent.p_nameShort if mTangent else None,
                        'matched sphere' if mTangent else 'fell back to main')))

                if str_shape_mode == 'segmentHandle':
                    cast_origin = None
                    if mTangent and str_meshShape:
                        cast_origin = rig_shapes_bezier_sub_cast_origin(
                            self, mSub, str_meshShape, pos_chain)
                    rig_shapes_bezier_segment_handle_shape(
                        self, mSub, mHandleFactory, aim_vector, offset,
                        control_type='accent',
                        ml_chain=ml_spacing_chain or ml_bezierMainIK,
                        cast_origin=cast_origin)
                else:
                    rig_shapes_bezier_ik_shape_from_fk(
                        self, mSub, ml_fkShapes[fk_idx], 'sphere', mSub, f_subScale)
                    mBlock.asHandleFactory(mSub.mNode).color(
                        mSub.mNode, controlType='accent')
                mSub.p_parent = mMain

                mTrackCrv = rig_shapes_bezier_main_to_sub_track(
                    self, mMain, mSub, str_nameMod, mHandleFactory)
                self.ml_bezierIKTrackCurves.append(mTrackCrv)

                ml_subs.append(mSub)
                self.ml_bezierIKSubControls.append(mSub)

            str_slot = rig_shapes_bezier_main_slot_key(
                mMain, ml_bezierMainIK, m_slot_base, m_slot_end)
            self.md_bezierIKSubsBySlot[str_slot] = ml_subs
            mRigNull.msgList_connect(
                bezier_ik_slot_msglist_attr(str_slot),
                [mObj.mNode for mObj in ml_subs])
    finally:
        if mCastMesh:
            mCastMesh.delete()

    if self.ml_bezierIKSubControls:
        mRigNull.msgList_connect(
            'bezierIKSubControls',
            [mObj.mNode for mObj in self.ml_bezierIKSubControls])
    if self.ml_bezierIKTrackCurves:
        mRigNull.msgList_connect(
            'bezierIKTrackCurves',
            [mObj.mNode for mObj in self.ml_bezierIKTrackCurves])


def bezier_ik_block_twist_world_up_vectors(mBlock):
    """Block ikSplineTwistUpStart/End enums → (v_start, v_end) for spline IK WU vectors."""
    if not mBlock or not mBlock.hasAttr('ikSplineTwistUpStart'):
        return None, None
    _str_start = mBlock.getEnumValueString('ikSplineTwistUpStart')
    _str_end = mBlock.getEnumValueString('ikSplineTwistUpEnd')
    if not _str_start or not _str_end:
        return None, None
    return (
        VALID.simpleAxis(_str_start).p_vector,
        VALID.simpleAxis(_str_end).p_vector)


def bezier_ik_wire_handle_twist_from_controls(
        mIKHandle,
        mTwistAddStart,
        mTwistAddEnd,
        ik_end_twist_connect=True,
        mSettings=None):
    """
    Bezier IK: drive ikSpline handle dTwistStart/End from twistBaseAdd / twistEndAdd only.

    Main twist comes from advanced-twist world-up objects; these adds are artist offsets.
    """
    _str_func = 'bezier_ik_wire_handle_twist_from_controls'
    if not mIKHandle:
        return
    _ik = mIKHandle.mNode if hasattr(mIKHandle, 'mNode') else str(mIKHandle)
    if not mc.attributeQuery('dTwistStart', node=_ik, exists=True):
        log.warning(cgmGEN.logString_msg(
            _str_func, 'skip | {0} has no dTwistStart (start/end twist mode?)'.format(_ik)))
        return

    if ik_end_twist_connect and mTwistAddStart and mTwistAddEnd:
        mPlug_add_end = cgmMeta.cgmAttr(
            mTwistAddEnd.mNode, 'twistEndAdd',
            attrType='float', keyable=True, hidden=False)
        mPlug_add_start = cgmMeta.cgmAttr(
            mTwistAddStart.mNode, 'twistBaseAdd',
            attrType='float', keyable=True, hidden=False)
        mPlug_add_end.doConnectOut('{0}.dTwistEnd'.format(_ik))
        mPlug_add_start.doConnectOut('{0}.dTwistStart'.format(_ik))
    elif mSettings:
        ATTR.copy_to(_ik, 'dTwistEnd', mSettings.mNode, driven='source')
        ATTR.copy_to(_ik, 'dTwistStart', mSettings.mNode, driven='source')


def bezier_ik_connect_spline_advanced_twist(
        mDriverCurve,
        mIKHandle,
        mBlock,
        d_orientation,
        mWorldUpStart,
        mWorldUpEnd,
        str_mainRotAxis=None,
        wire_driver_twist_from_mains=False,
        v_worldUpStart=None,
        v_worldUpEnd=None):
    """
    Driver optional handle twist + ikSpline advanced twist: Object Rotation Up
    (Start/End), dForwardAxis / dWorldUpAxis, WU matrices from start/end controls.

    Segment/Head: call after rig_frame bezier handle twist wiring (wire_driver_twist_from_mains=False).
    Limb roll sections: wire_driver_twist_from_mains=True is legacy kw only — no handle twist
    from section mains (world-up objects carry twist).
    """
    _str_func = 'bezier_ik_connect_spline_advanced_twist'
    if not mDriverCurve or not mIKHandle:
        return
    if not mWorldUpStart or not mWorldUpEnd:
        log.warning(cgmGEN.logString_msg(
            _str_func, 'skip | missing world up start/end controls'))
        return

    if v_worldUpStart is None and v_worldUpEnd is None and mBlock:
        v_worldUpStart, v_worldUpEnd = bezier_ik_block_twist_world_up_vectors(mBlock)

    _d_orient = d_orientation or {}
    _str_fwd = _d_orient.get('stringAim') or '{0}+'.format(_d_orient.get('str', 'zyx')[0])
    _str_up = _d_orient.get('stringUp') or '{0}+'.format(_d_orient.get('str', 'zyx')[1])
    try:
        mFwd = VALID.simpleAxis(_str_fwd)
        mUp = VALID.simpleAxis(_str_up)
        if v_worldUpStart is not None or v_worldUpEnd is not None:
            log.info(cgmGEN.logString_msg(
                _str_func,
                'WU vectors start={0} end={1}'.format(v_worldUpStart, v_worldUpEnd)))
        RIGDYN._apply_hair_spline_ik_advanced_twist(
            mIKHandle,
            mFwd,
            mUp,
            mWorldUpStart,
            mWorldUpEnd,
            v_worldUpStart=v_worldUpStart,
            v_worldUpEnd=v_worldUpEnd)
    except Exception as err:
        log.warning(cgmGEN.logString_msg(_str_func, 'advanced WU | {0}'.format(err)))


def segment_bezier_mains_from_handle_joints(mRigNull, mBlock=None):
    """Ordered bezier CV mains for Segment segmentType=bezier (full handleJoints chain)."""
    ml_handles = mRigNull.msgList_get('handleJoints') or []
    return list(ml_handles)


def segment_bezier_main_slot_key(mMain, ml_mains):
    """Slot id for segment handle mains: base | midN | end."""
    if not ml_mains:
        return 'mid0'
    if mMain == ml_mains[0]:
        return 'base'
    if mMain == ml_mains[-1]:
        return 'end'
    int_mid = 0
    for m in ml_mains[1:-1]:
        int_mid += 1
        if m == mMain:
            return 'mid{0}'.format(int_mid)
    return 'mid0'


def bezier_ik_pickwalk_controls_from_mains(ml_mains, md_subs_by_slot=None):
    """Pickwalk along handle mains (segment segmentType=bezier)."""
    if not ml_mains:
        return []
    ml_out = []
    int_last = len(ml_mains) - 1
    md_subs = dict(md_subs_by_slot or {})
    for i, mMain in enumerate(ml_mains):
        ml_subs = bezier_ik_subs_for_main_pickwalk(
            mMain, ml_mains, md_subs, slot_key_fn=segment_bezier_main_slot_key)
        bezier_ik_pickwalk_append_main_index(ml_out, i, int_last, mMain, ml_subs)
    return ml_out


def bezier_ik_rig_controls_build_controls_segment_bezier(mRigNull, ml_mains, md_subs_by_slot=None):
    """Build controlsSegmentBezier pickwalk + flat bezierIKSubControls on rigNull."""
    if not ml_mains:
        return []
    bezier_ik_connect_main_sub_msglists_for_mains(
        ml_mains, md_subs_by_slot, ml_mains[0], ml_mains[-1])
    ml_pickwalk = bezier_ik_pickwalk_controls_from_mains(ml_mains, md_subs_by_slot)
    ml_dags = bezier_ik_filter_pickwalk_dags(ml_pickwalk, ml_mains)
    if ml_dags:
        mRigNull.msgList_connect(
            BEZIER_IK_AGGREGATE_MSGLIST_LIMB,
            [mObj.mNode for mObj in ml_dags])
    set_main_longs = {m.p_nameLong for m in ml_mains if m}
    ml_subs_flat = [m for m in ml_dags if m.p_nameLong not in set_main_longs]
    if ml_subs_flat:
        mRigNull.msgList_connect(
            'bezierIKSubControls',
            [mObj.mNode for mObj in ml_subs_flat])
    return ml_dags


def rig_shapes_bezier_segment_handles(self, ml_fkShapes, ml_fkCastTargets, mHandleFactory):
    """Bezier CV mains + subs on rigNull handleJoints (Segment segmentType=bezier)."""
    mRigNull = self.mRigNull
    mBlock = self.mBlock
    self.ml_bezierIKSubControls = []
    self.ml_bezierIKTrackCurves = []
    self.md_bezierIKSubsBySlot = {}

    ml_mains = segment_bezier_mains_from_handle_joints(mRigNull, mBlock)
    if len(ml_mains) < 2:
        log.warning('rig_shapes_bezier_segment_handles | need 2+ handleJoints, got {0}'.format(
            len(ml_mains)))
        return

    if not ml_fkShapes:
        log.warning(cgmGEN.logString_msg(
            'rig_shapes_bezier_segment_handles', 'skip | missing fk shapes'))
        return

    str_shape_mode = block_ik_bezier_control_shape(mBlock)
    offset = getattr(self, 'v_offset', None)
    aim_vector = (
        rig_shapes_bezier_cast_aim_vector(self)
        if str_shape_mode == 'segmentHandle' else None)
    ml_spacing_chain = rig_shapes_bezier_module_joint_spacing_chain(mRigNull)
    for i, mMain in enumerate(ml_mains):
        fk_idx = rig_shapes_closest_fk_shape_idx(mMain.p_position, ml_fkCastTargets)
        if str_shape_mode == 'segmentHandle':
            rig_shapes_bezier_main_cube_cast_sized(
                self, mMain, ml_fkShapes[fk_idx], offset=offset)
        else:
            rig_shapes_bezier_ik_cube_from_fk(
                self, mMain, mMain, ml_fkShapes[fk_idx], scale=1.2)
        rig_shapes_bezier_main_ik_type(mMain, mHandleFactory)

        v_main = mMain.p_position
        l_sub_defs = []
        if i == 0:
            l_sub_defs.append(('forward', ml_mains[i + 1].p_position))
        elif i == len(ml_mains) - 1:
            l_sub_defs.append(('back', ml_mains[i - 1].p_position))
        else:
            l_sub_defs.append(('back', ml_mains[i - 1].p_position))
            l_sub_defs.append(('forward', ml_mains[i + 1].p_position))

        ml_subs = []
        for str_nameMod, v_neighbor in l_sub_defs:
            mSub = mMain.doCreateAt(setClass=True)
            mSub.p_position = rig_shapes_bezier_sub_pos(v_main, v_neighbor)
            mSub.doCopyNameTagsFromObject(
                mMain.mNode,
                ignore=['cgmType', 'cgmTypeModifier', 'cgmNameModifier', 'cgmAlias'])
            mSub.doStore('cgmTypeModifier', 'ikBezierSub')
            mSub.doStore('cgmNameModifier', str_nameMod)
            mSub.doStore('cgmType', 'handle')
            mSub.doName()

            if str_shape_mode == 'segmentHandle':
                rig_shapes_bezier_segment_handle_shape(
                    self, mSub, mHandleFactory, aim_vector, offset,
                    control_type='accent',
                    ml_chain=ml_spacing_chain or ml_mains)
            else:
                rig_shapes_bezier_ik_shape_from_fk(
                    self, mSub, ml_fkShapes[fk_idx], 'sphere', mSub, 1.2)
                mHandleFactory.color(mSub.mNode, controlType='accent')
            mSub.p_parent = mMain

            mTrackCrv = rig_shapes_bezier_main_to_sub_track(
                self, mMain, mSub, str_nameMod, mHandleFactory)
            self.ml_bezierIKTrackCurves.append(mTrackCrv)
            ml_subs.append(mSub)
            self.ml_bezierIKSubControls.append(mSub)

        str_slot = segment_bezier_main_slot_key(mMain, ml_mains)
        self.md_bezierIKSubsBySlot[str_slot] = ml_subs
        mRigNull.msgList_connect(
            bezier_ik_slot_msglist_attr(str_slot),
            [mObj.mNode for mObj in ml_subs])

    if self.ml_bezierIKSubControls:
        mRigNull.msgList_connect(
            'bezierIKSubControls',
            [mObj.mNode for mObj in self.ml_bezierIKSubControls])
    if self.ml_bezierIKTrackCurves:
        mRigNull.msgList_connect(
            'bezierIKTrackCurves',
            [mObj.mNode for mObj in self.ml_bezierIKTrackCurves])

    log.info(cgmGEN.logString_msg(
        'rig_shapes_bezier_segment_handles',
        'mains={0} subs={1} tracks={2}'.format(
            len(ml_mains),
            len(self.ml_bezierIKSubControls),
            len(self.ml_bezierIKTrackCurves))))


def rig_controls_bezier_segment_handles(
        self, mRigNull, ml_controlsAll, ml_blendJoints, ml_fkJoints,
        d_controlSpaces, mPlug_visSub):
    """MODULECONTROL register for segment handle bezier mains/subs."""
    import cgm.core.mrs.lib.ModuleControlFactory as MODULECONTROL

    _str_func = 'rig_controls_bezier_segment_handles'
    ml_mains = segment_bezier_mains_from_handle_joints(mRigNull, self.mBlock)
    if not ml_mains:
        log.warning('|{0}| >> no handle bezier mains'.format(_str_func))
        return

    d_mid_spaces = copy.copy(d_controlSpaces)
    if d_mid_spaces.get('addSpacePivots'):
        d_mid_spaces.pop('addSpacePivots')

    # Subs are doCreateAt children of their main (same frame), so both mirror alike.
    str_mirrorAxis = 'translateX,rotateY,rotateZ'

    md_registered = {}
    for i, mMain in enumerate(ml_mains):
        _d = MODULECONTROL.register(
            mMain,
            addDynParentGroup=True,
            mirrorSide=self.d_module['mirrorDirection'],
            mirrorAxis=str_mirrorAxis,
            makeAimable=True,
            **d_mid_spaces)
        mMain = _d['mObj']
        md_registered[mMain.mNode] = mMain
        if ml_blendJoints and i < len(ml_blendJoints):
            mMain.masterGroup.parent = ml_blendJoints[i]
        elif ml_fkJoints:
            mMain.masterGroup.parent = ml_fkJoints[min(i, len(ml_fkJoints) - 1)]
        ml_controlsAll.append(mMain)
        ATTR.connect(
            mPlug_visSub.p_combinedShortName,
            '{0}.visibility'.format(mMain.masterGroup.mNode))
        ATTR.set_hidden(mMain.mNode, 'radius', True)

    ml_subs = (
        mRigNull.msgList_get('bezierIKSubControls')
        or self.ml_bezierIKSubControls
        or [])
    for mSub in ml_subs:
        if not mSub:
            continue
        nid = mSub.mNode
        if nid in md_registered:
            continue
        mParentMain = mSub.getParent(asMeta=True)
        _d = MODULECONTROL.register(
            mSub,
            addDynParentGroup=False,
            mirrorSide=self.d_module['mirrorDirection'],
            mirrorAxis=str_mirrorAxis,
            makeAimable=False)
        mSub = _d['mObj']
        md_registered[nid] = mSub
        if mc.attributeQuery('radius', node=mSub.mNode, exists=True):
            ATTR.set_hidden(mSub.mNode, 'radius', True)
        if mParentMain:
            mParentMain = md_registered.get(mParentMain.mNode, mParentMain)
            mSub.masterGroup.p_parent = mParentMain
        ml_controlsAll.append(mSub)

    bezier_ik_reinit_session_meta(self)
    bezier_ik_rig_controls_build_controls_segment_bezier(
        mRigNull, ml_mains, self.md_bezierIKSubsBySlot)


def rig_controls_bezier_segment_parent_hips_chain(
        self, mRigNull, ml_controlsAll, mRootParent, ml_ikJoints,
        d_controlSpaces, mPlug_visSub):
    """
    Segment ikSetup=bezier + ikBase=hips: register chain bezier mains/subs
    as visSub handles (like segmentType=bezier handle CVs). Hip/chest controlIK*
    are registered separately as main IK.
    """
    import cgm.core.mrs.lib.ModuleControlFactory as MODULECONTROL

    _str_func = 'rig_controls_bezier_segment_parent_hips_chain'
    ml_mains = bezier_ik_resolve_main_ik_list(mRigNull, self.ml_ikMidControls)
    if len(ml_mains) < 2:
        log.warning(cgmGEN.logString_msg(_str_func, 'skip | need 2+ bezier mains'))
        return

    d_mid_spaces = copy.copy(d_controlSpaces)
    if d_mid_spaces.get('addSpacePivots'):
        d_mid_spaces.pop('addSpacePivots')

    ml_ik = ml_ikJoints or mRigNull.msgList_get('ikJoints', asMeta=True) or []
    int_handle_end = getattr(self, 'int_handleEndIdx', -1)
    m_chain_start = mRigNull.getMessageAsMeta('bezierIKChainStart')
    m_chain_end = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    str_vis_sub = mPlug_visSub.p_combinedShortName

    # Subs are doCreateAt children of their main (same frame), so both mirror alike.
    str_mirrorAxis = 'translateX,rotateY,rotateZ'

    md_registered = {}
    for mMain in ml_mains:
        _d = MODULECONTROL.register(
            mMain,
            addDynParentGroup=True,
            mirrorSide=self.d_module['mirrorDirection'],
            mirrorAxis=str_mirrorAxis,
            makeAimable=True,
            **d_mid_spaces)
        mMain = _d['mObj']
        md_registered[mMain.mNode] = mMain
        mMain.masterGroup.parent = mRootParent
        if ml_ik:
            if m_chain_start and mMain.p_nameLong == m_chain_start.p_nameLong:
                self.atUtils('get_switchTarget', mMain, ml_ik[0])
            elif m_chain_end and mMain.p_nameLong == m_chain_end.p_nameLong:
                idx = int_handle_end
                if abs(idx) >= len(ml_ik):
                    idx = -1
                self.atUtils('get_switchTarget', mMain, ml_ik[idx])
            else:
                self.atUtils(
                    'get_switchTarget',
                    mMain,
                    DIST.get_closestTarget(
                        mMain.mNode, [mJ.mNode for mJ in ml_ik]))
        ATTR.connect(str_vis_sub, '{0}.visibility'.format(mMain.masterGroup.mNode))
        if mc.attributeQuery('radius', node=mMain.mNode, exists=True):
            ATTR.set_hidden(mMain.mNode, 'radius', True)
        ml_controlsAll.append(mMain)

    m_start_reg = mRigNull.getMessageAsMeta('bezierIKChainStart')
    m_end_reg = mRigNull.getMessageAsMeta('bezierIKChainEnd')
    ml_mid_reg = []
    for mMain in bezier_ik_resolve_main_ik_list(mRigNull, self.ml_ikMidControls):
        if m_start_reg and mMain.p_nameLong == m_start_reg.p_nameLong:
            continue
        if m_end_reg and mMain.p_nameLong == m_end_reg.p_nameLong:
            continue
        ml_mid_reg.append(mMain)
    if ml_mid_reg:
        self.ml_ikMidControls = ml_mid_reg
        mRigNull.msgList_connect(
            'controlSegMidIK',
            [mObj.mNode for mObj in self.ml_ikMidControls])

    ml_subs = (
        mRigNull.msgList_get('bezierIKSubControls')
        or self.ml_bezierIKSubControls
        or [])
    for mSub in ml_subs:
        if not mSub:
            continue
        if mSub.mNode in md_registered:
            continue
        mParentMain = mSub.getParent(asMeta=True)
        _d = MODULECONTROL.register(
            mSub,
            addDynParentGroup=False,
            mirrorSide=self.d_module['mirrorDirection'],
            mirrorAxis=str_mirrorAxis,
            makeAimable=False)
        mSub = _d['mObj']
        md_registered[mSub.mNode] = mSub
        if mc.attributeQuery('radius', node=mSub.mNode, exists=True):
            ATTR.set_hidden(mSub.mNode, 'radius', True)
        if mParentMain:
            mParentMain = md_registered.get(mParentMain.mNode, mParentMain)
            mSub.masterGroup.p_parent = mParentMain
        ml_controlsAll.append(mSub)

    bezier_ik_reinit_session_meta(self)
    bezier_ik_rig_controls_build_controls_ik(mRigNull, self.md_bezierIKSubsBySlot)
    log.info(cgmGEN.logString_msg(
        _str_func,
        'mains={0} subs={1}'.format(len(ml_mains), len(ml_subs))))


def _segment_bezier_should_run_spline_stretch(self, mBlock):
    if not getattr(self, 'b_scaleSetup', False):
        return False
    if not mBlock.hasAttr('squash') or not mBlock.squash:
        return True
    str_mode = mBlock.getEnumValueString('squash')
    return str_mode in ['simple', 'both', 'none']


def _segment_bezier_volume_squash_active(mBlock):
    if not mBlock.hasAttr('squash') or not mBlock.squash:
        return False
    return mBlock.getEnumValueString('squash') in ['simple', 'both']


def _segment_bezier_rig_segments_joint_chain(self, ml_segJoints, mRoot):
    """Parent segmentJoints, segMeasure scale, spline-end dup for ikSpline span."""
    for mJnt in ml_segJoints:
        mJnt.drawStyle = 2
        ATTR.set(mJnt.mNode, 'radius', 0)
        mJnt.segmentScaleCompensate = False

    ml_segJoints[0].parent = mRoot

    res_seg_scale = self.UTILS.get_blockScale(self, 'segMeasure', ml_segJoints)
    mPlug_masterScale = res_seg_scale[0]
    mMasterCurve = res_seg_scale[1]
    self.fnc_connect_toRigGutsVis(mMasterCurve)
    mMasterCurve.p_parent = mRoot

    for i, mJnt in enumerate(ml_segJoints[1:], 1):
        mJnt.p_parent = ml_segJoints[i - 1]

    ml_ik_use = copy.copy(ml_segJoints)
    m_ik_spline_end = ml_segJoints[-1].doDuplicate()
    m_ik_spline_end.rename('{0}_splineEnd'.format(ml_segJoints[-1].p_nameBase))
    ml_ik_use[-1] = m_ik_spline_end
    m_ik_spline_end.p_parent = ml_segJoints[-1].p_parent

    return ml_ik_use, m_ik_spline_end, mPlug_masterScale, mMasterCurve


def _segment_bezier_rig_segments_stretch(
        self, mBlock, mRigNull, ml_seg_joints, ml_ik_use, m_driver_curve,
        mSettings, mPlug_masterScale, d_squash_share, str_base):
    """bezier_spline_stretch on segment ik span; sets d_segmentBezierStretch."""
    import cgm.core.rig.ik_utils as IK

    if not _segment_bezier_should_run_spline_stretch(self, mBlock):
        return

    _b_volume_squash = _segment_bezier_volume_squash_active(mBlock)
    _str_aim = bezier_ik_stretch_aim_axis(self)
    _squash_main = (
        (d_squash_share or {}).get('squashStretchMain')
        or (getattr(self, 'd_squashStretch', None) or {}).get('squashStretchMain')
        or 'arcLength')
    if mBlock.squashMeasure:
        _squash_main = mBlock.getEnumValueString('squashMeasure') or _squash_main

    b_scale_stretch = self.str_segmentStretchBy == 'scale'
    # Deform chain is ml_seg_joints; ml_ik_use[-1] is a spline-end dup for ikSpline.
    if ml_seg_joints:
        for mJnt in ml_seg_joints:
            mJnt.segmentScaleCompensate = b_scale_stretch
    if ml_ik_use and ml_seg_joints:
        m_spline_end = ml_ik_use[-1]
        if m_spline_end.mNode != ml_seg_joints[-1].mNode:
            m_spline_end.segmentScaleCompensate = False

    d_stretch = IK.bezier_spline_stretch(
        jointList=[mObj.mNode for mObj in ml_ik_use],
        mDriverCurve=m_driver_curve,
        mSettings=mSettings,
        aimAxis=_str_aim,
        stretchBy=self.str_segmentStretchBy,
        globalScalePlug=mPlug_masterScale.p_combinedShortName if mPlug_masterScale else None,
        baseName=str_base,
        squashStretchMain=_squash_main,
        extraSquashControl=mBlock.squashExtraControl if _b_volume_squash else False,
        extraInflateControl=False,
        squashFactorMin=mBlock.squashFactorMin,
        squashFactorMax=mBlock.squashFactorMax,
        squashFactorMode=self.str_squashFactorMode,
        parentGutsTo=mRigNull,
        inflateDriveDirectParents=False,
        useUndoChunk=False)
    self.d_segmentBezierStretch = d_stretch

    if mSettings:
        if mSettings.hasAttr('stretch'):
            ATTR.set_default(mSettings.mNode, 'stretch', 1.0)
            ATTR.set(mSettings.mNode, 'stretch', 1.0)
        if mSettings.hasAttr('squash'):
            if _b_volume_squash:
                ATTR.set_default(mSettings.mNode, 'squash', 1.0)
                ATTR.set(mSettings.mNode, 'squash', 1.0)
            else:
                ATTR.set_default(mSettings.mNode, 'squash', 0.0)
                ATTR.set(mSettings.mNode, 'squash', 0.0)


def _segment_bezier_ik_subs_per_main_from_rig(self, mRigNull, ml_bezier_main_ik):
    """Parallel sub lists for module IK bezier mains (rig_frame wire order)."""
    m_slot_base = mRigNull.getMessageAsMeta('bezierIKChainStart') or ml_bezier_main_ik[0]
    m_slot_end = mRigNull.getMessageAsMeta('bezierIKChainEnd') or ml_bezier_main_ik[-1]
    ml_bezier_subs_per_main = []
    for mMain in ml_bezier_main_ik:
        str_slot = rig_shapes_bezier_main_slot_key(
            mMain, ml_bezier_main_ik, m_slot_base, m_slot_end)
        ml_bezier_subs_per_main.append(
            list((self.md_bezierIKSubsBySlot or {}).get(str_slot, [])))
    return ml_bezier_subs_per_main


def segment_rig_segments_bezier_shared_module_curve(
        self, mRigNull, mBlock, mModule, ml_segJoints, mRoot, mSettings,
        d_squash_share=None):
    """
    segmentType=bezier + ikSetup=bezier: own bezierIKCurve + driver on segmentJoints
    (avoids DG cycles from reusing module bezier shape). CVs driven from the same
    module IK bezier mains/subs already wired on bezierIKCurve in rig_frame.
    """
    import cgm.core.rig.ik_utils as IK
    import cgm.core.rig.bezier_utils as RIGBEZIER

    _str_func = 'segment_rig_segments_bezier_shared_module_curve'
    ml_ik_use, m_ik_spline_end, mPlug_masterScale, mMasterCurve = (
        _segment_bezier_rig_segments_joint_chain(self, ml_segJoints, mRoot))

    ml_bezier_main_ik = bezier_ik_resolve_main_ik_list(
        mRigNull, getattr(self, 'ml_ikMidControls', None))
    if len(ml_bezier_main_ik) < 2:
        log.warning('|{0}| >> need 2+ module IK bezier mains'.format(_str_func))
        return

    ml_bezier_subs_per_main = _segment_bezier_ik_subs_per_main_from_rig(
        self, mRigNull, ml_bezier_main_ik)
    int_bezier_sections = max(1, len(ml_bezier_main_ik) - 1)
    str_base = '{0}_seg_ikBezier'.format(self.d_module['partName'])

    log.info(cgmGEN.logString_msg(
        _str_func,
        'parallelSegmentCurve:True | segJoints:{0} | ikMains:{1} sections:{2}'.format(
            len(ml_ik_use), len(ml_bezier_main_ik), int_bezier_sections)))

    res_bezier = IK.bezier_spline(
        jointList=[mObj.mNode for mObj in ml_ik_use],
        baseName=str_base,
        bezierSections=int_bezier_sections,
        bezierAnchorMode=block_bezier_anchor_mode(mBlock),
        advancedTwistSetup=True,
        moduleInstance=mModule,
        parentGutsTo=mRigNull,
        useUndoChunk=False)

    m_seg_bezier = res_bezier['mBezierCurve']
    m_seg_driver = res_bezier['mDriverCurve']
    m_seg_ik_handle = res_bezier['mIKHandle']

    mRigNull.connectChildNode(
        m_seg_bezier.mNode, 'segmentBezierIKCurve', 'rigNull')
    mRigNull.connectChildNode(
        m_seg_driver.mNode, 'segmentBezierIKDriverCurve', 'rigNull')
    mRigNull.connectChildNode(
        m_seg_ik_handle.mNode, 'segmentBezierIKSplineHandle', 'rigNull')

    res_wire = RIGBEZIER.bezier_controls_wire_from_handles(
        m_seg_bezier,
        ml_anchorControls=ml_bezier_main_ik,
        ml_subs_per_main=ml_bezier_subs_per_main,
        baseName=str_base,
        templateCurve=True,
        snapHandles=False)

    m_seg_controls_grp = res_wire.get('mControlsGroup')
    if m_seg_controls_grp:
        mRigNull.connectChildNode(
            m_seg_controls_grp.mNode, 'segmentBezierIKControlsGrp', 'rigNull')

    ml_guts_vis = [
        m_seg_bezier, m_seg_driver, m_seg_ik_handle, mMasterCurve]
    if m_seg_controls_grp:
        ml_guts_vis.append(m_seg_controls_grp)
    self.fnc_connect_toRigGutsVis(ml_guts_vis)

    if mPlug_masterScale and m_seg_driver.hasAttr('masterScale'):
        m_seg_driver.doConnectIn(
            'masterScale', mPlug_masterScale.p_combinedShortName)

    bezier_ik_connect_spline_advanced_twist(
        m_seg_driver,
        m_seg_ik_handle,
        mBlock,
        self.d_orientation,
        mWorldUpStart=ml_bezier_main_ik[0],
        mWorldUpEnd=ml_bezier_main_ik[-1],
        wire_driver_twist_from_mains=False)

    mc.pointConstraint(
        [m_ik_spline_end.mNode], ml_segJoints[-1].mNode, maintainOffset=True)

    _segment_bezier_rig_segments_stretch(
        self, mBlock, mRigNull, ml_segJoints, ml_ik_use, m_seg_driver, mSettings,
        mPlug_masterScale, d_squash_share, str_base)

    if mSettings and mc.attributeQuery('result_IKon', node=mSettings.mNode, exists=True):
        m_plug_ik_on = cgmMeta.cgmAttr(mSettings.mNode, 'result_IKon')
        rig_frame_bezier_ik_track_vis(
            mRigNull, m_plug_ik_on, ml_track_curves=self.ml_bezierIKTrackCurves)

    log.debug(cgmGEN._str_subLine)


def segment_rig_segments_bezier(self, mRigNull, mBlock, mModule, ml_segJoints,
                                ml_handleJoints, ml_blendJoints, mRoot, mSettings,
                                d_squash_share=None):
    """Single-chain bezier spline on segmentJoints; CV anchors = handleJoints."""
    import cgm.core.rig.ik_utils as IK
    import cgm.core.rig.bezier_utils as RIGBEZIER

    _str_func = 'segment_rig_segments_bezier'
    if len(ml_segJoints) < 2:
        log.warning('|{0}| >> need 2+ segment joints'.format(_str_func))
        return

    if segment_bezier_uses_module_ik_curve(mBlock):
        m_module_bezier = mRigNull.getMessageAsMeta('bezierIKCurve')
        m_module_driver = mRigNull.getMessageAsMeta('bezierIKDriverCurve')
        if m_module_bezier and m_module_driver:
            bezier_ik_reinit_session_meta(self)
            segment_rig_segments_bezier_shared_module_curve(
                self, mRigNull, mBlock, mModule, ml_segJoints, mRoot, mSettings,
                d_squash_share=d_squash_share)
            return
        log.warning(cgmGEN.logString_msg(
            _str_func,
            'parallelSegmentCurve:False | missing module bezier on rigNull — '
            'fallback handle-joint bezier'))

    bezier_ik_reinit_session_meta(self)
    ml_mains = segment_bezier_mains_from_handle_joints(mRigNull, mBlock)
    if len(ml_mains) < 2:
        log.warning('|{0}| >> need 2+ bezier mains'.format(_str_func))
        return

    md_subs = dict(self.md_bezierIKSubsBySlot or {})
    if not md_subs:
        for mMain in ml_mains:
            str_slot = segment_bezier_main_slot_key(mMain, ml_mains)
            ml_slot = mRigNull.msgList_get(bezier_ik_slot_msglist_attr(str_slot))
            if ml_slot:
                md_subs[str_slot] = ml_slot

    ml_bezier_subs_per_main = []
    for mMain in ml_mains:
        str_slot = segment_bezier_main_slot_key(mMain, ml_mains)
        ml_bezier_subs_per_main.append(list(md_subs.get(str_slot, [])))

    ml_ik_use, m_ik_spline_end, mPlug_masterScale, mMasterCurve = (
        _segment_bezier_rig_segments_joint_chain(self, ml_segJoints, mRoot))

    str_base = '{0}_seg_bezier'.format(self.d_module['partName'])
    int_bezier_sections = max(1, len(ml_mains) - 1)

    log.info(cgmGEN.logString_msg(
        _str_func,
        'mains={0} subs={1} joints={2} sections={3}'.format(
            len(ml_mains),
            sum(len(ml) for ml in ml_bezier_subs_per_main),
            len(ml_ik_use),
            int_bezier_sections)))

    res_bezier = IK.bezier_spline(
        jointList=[mObj.mNode for mObj in ml_ik_use],
        baseName=str_base,
        bezierSections=int_bezier_sections,
        bezierAnchorMode=block_bezier_anchor_mode(mBlock),
        advancedTwistSetup=True,
        moduleInstance=mModule,
        useUndoChunk=False)

    m_bezier_curve = res_bezier['mBezierCurve']
    m_driver_curve = res_bezier['mDriverCurve']
    m_ik_handle = res_bezier['mIKHandle']

    mRigNull.connectChildNode(m_bezier_curve.mNode, 'bezierIKCurve', 'rigNull')
    mRigNull.connectChildNode(m_driver_curve.mNode, 'bezierIKDriverCurve', 'rigNull')
    mRigNull.connectChildNode(m_ik_handle.mNode, 'ikSplineHandle', 'rigNull')

    res_wire = RIGBEZIER.bezier_controls_wire_from_handles(
        m_bezier_curve,
        ml_anchorControls=ml_mains,
        ml_subs_per_main=ml_bezier_subs_per_main,
        baseName=str_base,
        templateCurve=True,
        snapHandles=True)
    mRigNull.connectChildNode(
        res_wire['mControlsGroup'].mNode, 'bezierIKControlsGrp', 'rigNull')

    ml_guts_vis = [m_bezier_curve, m_driver_curve, m_ik_handle, mMasterCurve]
    m_controls_grp = res_wire.get('mControlsGroup')
    if m_controls_grp:
        ml_guts_vis.append(m_controls_grp)
    self.fnc_connect_toRigGutsVis(ml_guts_vis)

    if mPlug_masterScale and m_driver_curve.hasAttr('masterScale'):
        m_driver_curve.doConnectIn(
            'masterScale', mPlug_masterScale.p_combinedShortName)

    bezier_ik_connect_spline_advanced_twist(
        m_driver_curve,
        m_ik_handle,
        mBlock,
        self.d_orientation,
        mWorldUpStart=ml_mains[0],
        mWorldUpEnd=ml_mains[-1],
        wire_driver_twist_from_mains=True)

    mc.pointConstraint(
        [m_ik_spline_end.mNode], ml_segJoints[-1].mNode, maintainOffset=True)

    _segment_bezier_rig_segments_stretch(
        self, mBlock, mRigNull, ml_segJoints, ml_ik_use, m_driver_curve, mSettings,
        mPlug_masterScale, d_squash_share, str_base)

    if mSettings and mc.attributeQuery('result_IKon', node=mSettings.mNode, exists=True):
        m_plug_ik_on = cgmMeta.cgmAttr(mSettings.mNode, 'result_IKon')
        rig_frame_bezier_ik_track_vis(
            mRigNull, m_plug_ik_on, ml_track_curves=self.ml_bezierIKTrackCurves)

    log.debug(cgmGEN._str_subLine)
