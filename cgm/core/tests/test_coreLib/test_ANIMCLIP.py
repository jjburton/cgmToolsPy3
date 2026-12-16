"""
AnimClip Phase 1 curve round-trip + Phase 2 capture + Phase 3 paste + Phase 4 Pose mapping + Phase 6 animLayer.

Run from Toolbox Unittesting → Test Modules → coreLib → ANIMCLIP
(opens a new file).
"""
import os
import tempfile
import unittest
import logging

try:
    import maya.cmds as mc
    import cgm.core.lib.animClip_curve as ANIMCLIPCURVE
    import cgm.core.lib.animClip_dat as ANIMCLIPDAT
    import cgm.core.lib.attribute_utils as ATTR
    import cgm.core.lib.search_utils as SEARCH
    from cgm.core import cgm_General as cgmGEN
except ImportError:
    raise Exception('ANIMCLIP tests can only be run in Maya')

logging.basicConfig()
log = logging.getLogger(__name__.split('.')[-1])
log.setLevel(logging.INFO)


def _roundtrip(src, name='ac_rt'):
    cgmGEN._reloadMod(ANIMCLIPCURVE)
    snap = ANIMCLIPCURVE.snapshot(src)
    dst = ANIMCLIPCURVE.rebuild(snap, name=name)
    errs = ANIMCLIPCURVE.compare(snap, dst)
    return snap, dst, errs


def _curve(ctype='animCurveTL', name='ac_src', keys=None, weighted=False,
           pri='constant', poi='constant'):
    node = mc.createNode(ctype, name=name)
    keys = keys or [(1.0, 0.0, 'linear', 'linear', False)]
    for t, v, itt, ott, bd in keys:
        mc.setKeyframe(node, time=(t,), value=v, breakdown=bd)
    if keys:
        mc.keyTangent(node, edit=True, weightedTangents=bool(weighted))
        for i, (_t, _v, itt, ott, _bd) in enumerate(keys):
            idx = (i, i)
            mc.keyTangent(node, index=idx, edit=True, lock=False)
            mc.keyTangent(node, index=idx, edit=True,
                          inTangentType=itt, outTangentType=ott)
            mc.keyTangent(node, index=idx, edit=True, lock=True)
        mc.setInfinity(node, pri=pri, poi=poi)
        ANIMCLIPCURVE.set_curve_infinity(node, pri=pri, poi=poi)
    return node


class Test_curveRoundTrip(unittest.TestCase):
    def setUp(self):
        mc.file(new=True, f=True)
        cgmGEN._reloadMod(ANIMCLIPCURVE)
        cgmGEN._reloadMod(ANIMCLIPDAT)

    def _assert_rt(self, src, name='ac_rt'):
        snap, dst, errs = _roundtrip(src, name=name)
        self.assertFalse(errs, '\n'.join(errs))
        return snap, dst

    def test_linear(self):
        src = _curve(name='ac_lin', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (10.0, 5.0, 'linear', 'linear', False),
        ])
        self._assert_rt(src, 'ac_lin_rt')

    def test_spline(self):
        src = _curve(name='ac_spl', keys=[
            (1.0, 0.0, 'spline', 'spline', False),
            (5.0, 2.0, 'spline', 'spline', False),
            (12.0, 0.0, 'spline', 'spline', False),
        ])
        self._assert_rt(src, 'ac_spl_rt')

    def test_stepped(self):
        src = _curve(name='ac_stp', keys=[
            (1.0, 0.0, 'linear', 'step', False),
            (8.0, 3.0, 'linear', 'step', False),
        ])
        self._assert_rt(src, 'ac_stp_rt')

    def test_auto(self):
        src = _curve(name='ac_auto', keys=[
            (1.0, 0.0, 'auto', 'auto', False),
            (10.0, 4.0, 'auto', 'auto', False),
        ])
        self._assert_rt(src, 'ac_auto_rt')

    def test_weighted(self):
        src = _curve(name='ac_wt', weighted=True, keys=[
            (1.0, 0.0, 'spline', 'spline', False),
            (10.0, 6.0, 'spline', 'spline', False),
        ])
        mc.keyTangent(src, index=(0, 0), edit=True, lock=False, weightLock=False)
        mc.keyTangent(src, index=(0, 0), edit=True, inWeight=2.0, outWeight=3.5)
        mc.keyTangent(src, index=(0, 0), edit=True, lock=True, weightLock=True)
        self._assert_rt(src, 'ac_wt_rt')

    def test_breakdown(self):
        src = _curve(name='ac_bd', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (5.0, 1.0, 'linear', 'linear', True),
            (10.0, 2.0, 'linear', 'linear', False),
        ])
        self._assert_rt(src, 'ac_bd_rt')

    def test_infinity_constant(self):
        src = _curve(name='ac_inf_c', pri='constant', poi='constant', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (10.0, 2.0, 'linear', 'linear', False),
        ])
        self._assert_rt(src, 'ac_inf_c_rt')

    def test_infinity_cycle(self):
        src = _curve(name='ac_inf_y', pri='cycle', poi='cycle', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (10.0, 2.0, 'linear', 'linear', False),
        ])
        snap, _dst = self._assert_rt(src, 'ac_inf_y_rt')
        self.assertEqual(snap['preInfinity'], 'cycle')
        self.assertEqual(snap['postInfinity'], 'cycle')

    def test_animCurveTL(self):
        src = _curve('animCurveTL', 'ac_tl', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (4.0, 1.0, 'linear', 'linear', False),
        ])
        snap, _dst = self._assert_rt(src, 'ac_tl_rt')
        self.assertEqual(snap['curveType'], 'animCurveTL')

    def test_animCurveTA(self):
        src = _curve('animCurveTA', 'ac_ta', keys=[
            (1.0, 0.0, 'linear', 'linear', False),
            (4.0, 15.0, 'linear', 'linear', False),
        ])
        snap, _dst = self._assert_rt(src, 'ac_ta_rt')
        self.assertEqual(snap['curveType'], 'animCurveTA')

    def test_single_key(self):
        src = _curve(name='ac_one', keys=[
            (3.0, 7.0, 'linear', 'linear', False),
        ])
        self._assert_rt(src, 'ac_one_rt')

    def test_rejects_unitless(self):
        node = mc.createNode('animCurveUL', name='ac_ul')
        self.assertRaises(ValueError, ANIMCLIPCURVE.snapshot, node)

    def test_json_file_roundtrip(self):
        src = _curve(name='ac_json', keys=[
            (1.0, 0.0, 'spline', 'spline', False),
            (8.0, 2.5, 'spline', 'spline', False),
        ])
        clip = ANIMCLIPDAT.AnimClip()
        clip.from_curve(src)
        fd, path = tempfile.mkstemp(suffix='.cgmAnimClip')
        os.close(fd)
        try:
            self.assertTrue(clip.write(filepath=path))
            loaded = ANIMCLIPDAT.AnimClip()
            self.assertTrue(loaded.read(filepath=path))
            curve_dat = loaded.dat['objects'][0]['channels'][0]['curve']
            rebuilt = ANIMCLIPCURVE.rebuild(curve_dat, name='ac_json_rt')
            errs = ANIMCLIPCURVE.compare(src, rebuilt)
            self.assertFalse(errs, '\n'.join(errs))
        finally:
            if os.path.exists(path):
                os.remove(path)


class Test_capture(unittest.TestCase):
    def setUp(self):
        mc.file(new=True, f=True)
        cgmGEN._reloadMod(SEARCH)
        cgmGEN._reloadMod(ANIMCLIPCURVE)
        cgmGEN._reloadMod(ANIMCLIPDAT)
        ANIMCLIPDAT.reload_dependencies()

    def test_locator_tx_in_range(self):
        loc = mc.spaceLocator(name='ac_capLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=1, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=10, value=5)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=1, end=10)
        objs = clip.dat['objects']
        self.assertEqual(len(objs), 1)
        chans = objs[0]['channels']
        attrs = [c['attr'] for c in chans]
        self.assertIn('translateX', attrs)
        tx = [c for c in chans if c['attr'] == 'translateX'][0]
        self.assertEqual(len(tx['curve']['keys']), 2)
        times = [k['time'] for k in tx['curve']['keys']]
        self.assertEqual(len(times), 2)
        self.assertAlmostEqual(times[0], 0.0)
        self.assertAlmostEqual(times[1], 9.0)
        self.assertTrue(clip.dat.get('relative'))
        self.assertEqual(objs[0]['shortName'], 'ac_capLoc')
        self.assertFalse(clip.dat.get('namespace'))

    def test_capture_namespace_on_clip_header(self):
        if not mc.namespace(exists='acClipNS'):
            mc.namespace(add='acClipNS')
        loc = mc.spaceLocator(name='acClipNS:ac_nsLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=1, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=10, value=1)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=1, end=10)
        self.assertEqual(clip.dat.get('namespace'), 'acClipNS')
        obj = clip.dat['objects'][0]
        self.assertEqual(obj['shortName'], 'ac_nsLoc')
        self.assertNotIn(':', obj['shortName'])
        self.assertFalse(obj.get('namespace'))
        self.assertNotIn('acClipNS:', obj.get('longName') or '')

    def test_slice_drops_outside_keys(self):
        loc = mc.spaceLocator(name='ac_sliceLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=1, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=10, value=5)
        mc.setKeyframe(loc, attribute='translateX', time=50, value=9)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=1, end=10)
        tx = [c for c in clip.dat['objects'][0]['channels']
              if c['attr'] == 'translateX'][0]
        times = [k['time'] for k in tx['curve']['keys']]
        self.assertEqual(len(times), 2)
        self.assertTrue(all(0 <= t <= 9 for t in times))

    def test_relative_to_start(self):
        loc = mc.spaceLocator(name='ac_relLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=10, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=20, value=5)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=10, end=20)
        self.assertEqual(clip.dat['sourceStart'], 10)
        self.assertEqual(clip.dat['sourceEnd'], 20)
        tx = [c for c in clip.dat['objects'][0]['channels']
              if c['attr'] == 'translateX'][0]
        times = [k['time'] for k in tx['curve']['keys']]
        self.assertEqual(len(times), 2)
        self.assertAlmostEqual(times[0], 0.0)
        self.assertAlmostEqual(times[1], 10.0)

    def test_no_boundary_samples_unless_requested(self):
        loc = mc.spaceLocator(name='ac_noBoundLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=0, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=20, value=20)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=5, end=15)
        self.assertFalse(clip.dat.get('keyStartEnd'))
        chans = clip.dat['objects'][0]['channels']
        self.assertFalse(chans)

    def test_boundary_samples_unkeyed_start_end(self):
        loc = mc.spaceLocator(name='ac_boundLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=0, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=20, value=20)
        driver = ATTR.get_driver(loc, 'translateX', getNode=True, skipConversionNodes=True)
        mc.keyTangent(driver, edit=True, inTangentType='linear', outTangentType='linear')
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=5, end=15, keyStartEnd=True)
        tx = [c for c in clip.dat['objects'][0]['channels']
              if c['attr'] == 'translateX'][0]
        keys = tx['curve']['keys']
        self.assertEqual(len(keys), 2)
        self.assertAlmostEqual(keys[0]['time'], 0.0)
        self.assertAlmostEqual(keys[1]['time'], 10.0)
        self.assertAlmostEqual(keys[0]['value'], 5.0)
        self.assertAlmostEqual(keys[1]['value'], 15.0)

    def test_no_start_sample_when_pre_infinity(self):
        # Locator setKeyframe / connectAttr resets curve infinity; test the skip on a naked curve
        # the same way AnimClip.get does (snapshot → ensure_boundary_keys → slice → offset).
        src = _curve(name='ac_preInfCrv', pri='linear', poi='constant', keys=[
            (10.0, 0.0, 'linear', 'linear', False),
            (20.0, 10.0, 'linear', 'linear', False),
        ])
        snap = ANIMCLIPCURVE.snapshot(src)
        self.assertEqual(snap['preInfinity'], 'linear')
        dat = ANIMCLIPCURVE.ensure_boundary_keys(snap, src, 1, 20)
        dat = ANIMCLIPCURVE.slice_keys(dat, 1, 20)
        dat = ANIMCLIPCURVE.offset_keys(dat, 1)
        times = [round(k['time'], 4) for k in dat['keys']]
        self.assertNotIn(0.0, times)
        self.assertAlmostEqual(times[0], 9.0)
        self.assertEqual(dat['preInfinity'], 'linear')

    def test_no_end_sample_when_post_infinity(self):
        src = _curve(name='ac_postInfCrv', pri='constant', poi='cycle', keys=[
            (0.0, 0.0, 'linear', 'linear', False),
            (10.0, 10.0, 'linear', 'linear', False),
        ])
        snap = ANIMCLIPCURVE.snapshot(src)
        self.assertEqual(snap['postInfinity'], 'cycle')
        dat = ANIMCLIPCURVE.ensure_boundary_keys(snap, src, 0, 20)
        dat = ANIMCLIPCURVE.slice_keys(dat, 0, 20)
        dat = ANIMCLIPCURVE.offset_keys(dat, 0)
        times = [round(k['time'], 4) for k in dat['keys']]
        self.assertNotIn(20.0, times)
        self.assertEqual(len(times), 2)
        self.assertEqual(dat['postInfinity'], 'cycle')

    def test_interior_boundary_samples_with_cycle_infinity(self):
        src = _curve(name='ac_cycBoundCrv', pri='cycle', poi='cycle', keys=[
            (0.0, 0.0, 'linear', 'linear', False),
            (20.0, 20.0, 'linear', 'linear', False),
        ])
        snap = ANIMCLIPCURVE.snapshot(src)
        self.assertEqual(snap['preInfinity'], 'cycle')
        self.assertEqual(snap['postInfinity'], 'cycle')
        dat = ANIMCLIPCURVE.ensure_boundary_keys(snap, src, 5, 15)
        dat = ANIMCLIPCURVE.slice_keys(dat, 5, 15)
        dat = ANIMCLIPCURVE.offset_keys(dat, 5)
        keys = dat['keys']
        self.assertEqual(len(keys), 2)
        self.assertAlmostEqual(keys[0]['time'], 0.0)
        self.assertAlmostEqual(keys[1]['time'], 10.0)
        self.assertAlmostEqual(keys[0]['value'], 5.0)
        self.assertAlmostEqual(keys[1]['value'], 15.0)

    def test_follows_unitConversion_to_curve(self):
        loc = mc.spaceLocator(name='ac_ucLoc')[0]
        curve = mc.createNode('animCurveTA', name='ac_ucCurve')
        mc.setKeyframe(curve, time=1, value=0)
        mc.setKeyframe(curve, time=10, value=15)
        uc = mc.createNode('unitConversion', name='ac_uc')
        mc.connectAttr('{}.output'.format(curve), '{}.input'.format(uc))
        mc.connectAttr('{}.output'.format(uc), '{}.rotateX'.format(loc))
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=1, end=10)
        chans = clip.dat['objects'][0]['channels']
        self.assertIn('rotateX', [c['attr'] for c in chans])
        rx = [c for c in chans if c['attr'] == 'rotateX'][0]
        self.assertEqual(len(rx['curve']['keys']), 2)
        self.assertEqual(rx['curve']['curveType'], 'animCurveTA')

    def test_paste_replace_at_frame(self):
        loc = mc.spaceLocator(name='ac_pasteLoc')[0]
        mc.setKeyframe(loc, attribute='translateX', time=10, value=0)
        mc.setKeyframe(loc, attribute='translateX', time=20, value=5)
        mc.select(loc)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=10, end=20)
        n = clip.apply(atFrame=50, mode='Replace', mapping='Name')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(loc, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertIn(50.0, by_time)
        self.assertIn(60.0, by_time)
        self.assertAlmostEqual(by_time[50.0], 0.0)
        self.assertAlmostEqual(by_time[60.0], 5.0)

    def test_paste_onto_unkeyed_other_object(self):
        src = mc.spaceLocator(name='ac_pasteSrc')[0]
        mc.setKeyframe(src, attribute='translateX', time=10, value=0)
        mc.setKeyframe(src, attribute='translateX', time=20, value=5)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=10, end=20)
        dst = mc.spaceLocator(name='ac_pasteDst')[0]
        mc.select(dst)
        n = clip.apply(atFrame=50, mode='Replace', mapping='Index')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        self.assertTrue(driver)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertIn(50.0, by_time)
        self.assertIn(60.0, by_time)
        self.assertAlmostEqual(by_time[50.0], 0.0)
        self.assertAlmostEqual(by_time[60.0], 5.0)

    def test_paste_insert_shifts_later_keys(self):
        src = mc.spaceLocator(name='ac_insSrc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=5)
        mc.setKeyframe(src, attribute='translateX', time=10, value=6)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_insDst')[0]
        mc.setKeyframe(dst, attribute='translateX', time=10, value=0)
        mc.setKeyframe(dst, attribute='translateX', time=30, value=10)
        mc.select(dst)
        n = clip.apply(atFrame=20, mode='Insert', mapping='Index')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[10.0], 0.0)
        self.assertAlmostEqual(by_time[20.0], 5.0)
        self.assertAlmostEqual(by_time[30.0], 6.0)
        self.assertAlmostEqual(by_time[40.0], 10.0)

    def test_paste_stripPrefix_mapping(self):
        src = mc.spaceLocator(name='pfx_ac_poseLoc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=3)
        mc.setKeyframe(src, attribute='translateX', time=10, value=7)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_poseLoc')[0]
        mc.select(dst)
        n = clip.apply(atFrame=40, mode='Replace', mapping='stripPrefix')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[40.0], 3.0)
        self.assertAlmostEqual(by_time[50.0], 7.0)

    def test_preview_mapping_does_not_paste(self):
        src = mc.spaceLocator(name='pfx_ac_prevLoc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=3)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_prevLoc')[0]
        mc.select(dst)
        pairs, nHit = ANIMCLIPDAT._preview_mapping(
            clip.dat.get('objects') or [], 'stripPrefix', clip.dat.get('namespace') or '')
        self.assertEqual(nHit, 1)
        self.assertEqual(pairs[0][1], 'ac_prevLoc')
        self.assertFalse(mc.keyframe(dst, query=True, name=True) or [])

    def test_metaData_falls_back_to_stripPrefix(self):
        src = mc.spaceLocator(name='pfx_ac_metaLoc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=3)
        mc.setKeyframe(src, attribute='translateX', time=10, value=7)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_metaLoc')[0]
        mc.select(dst)
        n = clip.apply(atFrame=40, mode='Replace', mapping='metaData')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[40.0], 3.0)
        self.assertAlmostEqual(by_time[50.0], 7.0)

    def test_pose_mapping_uses_selection_only(self):
        src = mc.spaceLocator(name='pfx_ac_leafLoc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=4)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        grp = mc.group(em=True, name='ac_leafGrp')
        dst = mc.spaceLocator(name='ac_leafLoc')[0]
        mc.parent(dst, grp)
        mc.select(grp)
        n = clip.apply(atFrame=20, mode='Replace', mapping='stripPrefix')
        self.assertEqual(n, 0)
        mc.select(dst)
        n = clip.apply(atFrame=20, mode='Replace', mapping='stripPrefix')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[20.0], 4.0)

    def test_mirrorIndex_mapping(self):
        import Red9.core.Red9_AnimationUtils as r9Anim
        mh = r9Anim.MirrorHierarchy()
        src = mc.spaceLocator(name='ac_mirSrc')[0]
        dst = mc.spaceLocator(name='ac_mirDst')[0]
        mh.setMirrorIDs(src, side='Left', slot=4)
        mh.setMirrorIDs(dst, side='Left', slot=4)
        mc.setKeyframe(src, attribute='translateX', time=0, value=2)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        mc.select(dst)
        n = clip.apply(atFrame=30, mode='Replace', mapping='mirrorIndex')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[30.0], 2.0)

    def test_mirrorIndex_ID_maps_opposite_side(self):
        import Red9.core.Red9_AnimationUtils as r9Anim
        mh = r9Anim.MirrorHierarchy()
        src = mc.spaceLocator(name='ac_mirIdSrc')[0]
        dst = mc.spaceLocator(name='ac_mirIdDst')[0]
        mh.setMirrorIDs(src, side='Left', slot=5)
        mh.setMirrorIDs(dst, side='Right', slot=5)
        mc.setKeyframe(src, attribute='translateX', time=0, value=8)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        mc.select(dst)
        n = clip.apply(atFrame=12, mode='Replace', mapping='mirrorIndex_ID')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[12.0], 8.0)

    def test_empty_selection_falls_back_to_name(self):
        src = mc.spaceLocator(name='ac_emptyMapLoc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=1)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        mc.rename(src, 'ac_emptyMapSrc')
        dst = mc.spaceLocator(name='ac_emptyMapLoc')[0]
        mc.select(cl=True)
        n = clip.apply(atFrame=5, mode='Replace', mapping='stripPrefix')
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[5.0], 1.0)

    def test_paste_to_animLayer_creates_layer_keys(self):
        src = mc.spaceLocator(name='ac_layerSrc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=9)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_layerDst')[0]
        mc.setKeyframe(dst, attribute='translateX', time=0, value=0)
        mc.select(dst)
        n = clip.apply(atFrame=20, mode='Replace', mapping='Index',
                       layer='ac_clipLayer', layerOverride=True)
        self.assertGreaterEqual(n, 1)
        self.assertTrue(mc.objExists('ac_clipLayer'))
        self.assertEqual(mc.nodeType('ac_clipLayer'), 'animLayer')
        self.assertTrue(mc.animLayer('ac_clipLayer', q=True, override=True))
        self.assertTrue(SEARCH.animLayer_contains('ac_clipLayer', dst, attr='translateX'))
        curves = mc.animLayer('ac_clipLayer', q=True, animCurves=True) or []
        self.assertTrue(curves)
        snap = ANIMCLIPCURVE.snapshot(curves[0])
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[20.0], 9.0)
        mc.currentTime(20)
        mc.animLayer('ac_clipLayer', e=True, mute=True)
        self.assertAlmostEqual(mc.getAttr(dst + '.translateX'), 0.0, places=3)
        mc.animLayer('ac_clipLayer', e=True, mute=False)
        self.assertAlmostEqual(mc.getAttr(dst + '.translateX'), 9.0, places=3)

    def _layered_src(self, name='ac_lyrSrc'):
        src = mc.spaceLocator(name=name)[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=0)
        mc.setKeyframe(src, attribute='translateX', time=10, value=10)
        mc.select(src)
        lyr = mc.animLayer('ac_capLayer', override=False)
        mc.animLayer(lyr, e=True, addSelectedObjects=True)
        mc.animLayer(lyr, e=True, weight=0.5)
        for l in ('BaseAnimation', lyr):
            mc.animLayer(l, e=True, selected=False, preferred=False)
        mc.animLayer(lyr, e=True, selected=True, preferred=True)
        mc.setKeyframe(src, attribute='translateX', time=5, value=3)
        return src, lyr

    def test_capture_animLayer_curves(self):
        src, lyr = self._layered_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        self.assertEqual(clip.dat['version'], 2)
        self.assertEqual([e['name'] for e in clip.dat['animLayers']], [lyr])
        self.assertFalse(clip.dat['animLayers'][0]['override'])
        self.assertAlmostEqual(clip.dat['animLayers'][0]['weight'], 0.5)
        ch = clip.dat['objects'][0]['channels'][0]
        self.assertEqual(len(ch['curve']['keys']), 2)
        self.assertEqual([(e['layer'], len(e['curve']['keys'])) for e in ch['layers']],
                         [(lyr, 1)])

    def test_paste_from_clip_recreates_layers(self):
        src, lyr = self._layered_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        mc.delete(lyr)
        dst = mc.spaceLocator(name='ac_lyrDst')[0]
        n = clip.apply(atFrame=20, mode='Replace', mapping='Index', layer='From Clip',
                       dests=[dst])
        self.assertEqual(n, 2)
        self.assertEqual(mc.nodeType(lyr), 'animLayer')
        self.assertFalse(bool(mc.animLayer(lyr, q=True, override=True)))
        self.assertAlmostEqual(mc.animLayer(lyr, q=True, weight=True), 0.5)
        base = ANIMCLIPCURVE.anim_layer_curve_for_plug('BaseAnimation', dst, 'translateX')
        by_time = {round(k['time'], 4): k['value']
                   for k in ANIMCLIPCURVE.snapshot(base)['keys']}
        self.assertEqual(sorted(by_time), [20.0, 30.0])
        layer_curve = ANIMCLIPCURVE.anim_layer_curve_for_plug(lyr, dst, 'translateX')
        by_time = {round(k['time'], 4): k['value']
                   for k in ANIMCLIPCURVE.snapshot(layer_curve)['keys']}
        self.assertEqual(sorted(by_time), [25.0])

    def _layer_only_src(self, name='ac_lyrOnlySrc'):
        """Control with a static base (tx 4, rx 30) and keys only on an additive layer."""
        src = mc.spaceLocator(name=name)[0]
        mc.setAttr(src + '.translateX', 4)
        mc.setAttr(src + '.rotateX', 30)
        mc.select(src)
        lyr = mc.animLayer('ac_onlyLayer', override=False)
        mc.animLayer(lyr, e=True, addSelectedObjects=True)
        for l in ('BaseAnimation', lyr):
            mc.animLayer(l, e=True, selected=False, preferred=False)
        mc.animLayer(lyr, e=True, selected=True, preferred=True)
        for a in ('translateX', 'rotateX'):
            mc.setKeyframe(src, attribute=a, time=5, value=2)
        return src, lyr

    def test_capture_layer_only_plug_stores_base_static(self):
        src, lyr = self._layer_only_src()
        self.assertAlmostEqual(ANIMCLIPCURVE.anim_layer_base_static(src, 'translateX'), 4.0)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        chans = dict((c['attr'], c) for c in clip.dat['objects'][0]['channels'])
        self.assertNotIn('curve', chans['translateX'])
        self.assertAlmostEqual(chans['translateX']['baseStatic'], 4.0)
        self.assertAlmostEqual(chans['rotateX']['baseStatic'], 30.0)

    def test_capture_keyed_base_has_no_base_static(self):
        src, lyr = self._layered_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        self.assertNotIn('baseStatic', clip.dat['objects'][0]['channels'][0])

    def _aliased_src(self, name='ac_aliasSrc', layerOnly=False):
        """Control whose scaleX is aliased to rigScale, with a keyed base (unless layerOnly) and an
        additive layer holding keys on rigScale and scaleY."""
        src = mc.spaceLocator(name=name)[0]
        mc.aliasAttr('rigScale', src + '.scaleX')
        if not layerOnly:
            mc.setKeyframe(src, attribute='rigScale', time=0, value=1)
            mc.setKeyframe(src, attribute='scaleY', time=0, value=1)
        mc.select(src)
        lyr = mc.animLayer('ac_aliasLayer', override=False)
        mc.animLayer(lyr, e=True, addSelectedObjects=True)
        for l in ('BaseAnimation', lyr):
            mc.animLayer(l, e=True, selected=False, preferred=False)
        mc.animLayer(lyr, e=True, selected=True, preferred=True)
        for a in ('rigScale', 'scaleY'):
            mc.setKeyframe(src, attribute=a, time=2, value=2)
            mc.setKeyframe(src, attribute=a, time=6, value=3)
        return src, lyr

    def test_capture_aliased_attr_keeps_layer_curves(self):
        src, lyr = self._aliased_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        chans = dict((c['attr'], c) for c in clip.dat['objects'][0]['channels'])
        # one row per plug, stored under the alias get_keyed reports (no duplicate 'scaleX' row)
        self.assertIn('rigScale', chans)
        self.assertNotIn('scaleX', chans)
        self.assertEqual(len(clip.dat['objects'][0]['channels']), len(chans))
        for a in ('rigScale', 'scaleY'):
            self.assertIn('curve', chans[a])
            self.assertEqual([l['layer'] for l in chans[a]['layers']], [lyr])
            self.assertEqual(len(chans[a]['layers'][0]['curve']['keys']), 2)
        self.assertEqual(ANIMCLIPDAT._obj_curve_count(clip.dat['objects'][0]), 4)

    def test_capture_aliased_layer_only_plug(self):
        src, lyr = self._aliased_src('ac_aliasOnlySrc', layerOnly=True)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        chans = [c['attr'] for c in clip.dat['objects'][0]['channels']]
        self.assertEqual(chans.count('rigScale'), 1)
        self.assertNotIn('scaleX', chans)
        ch = [c for c in clip.dat['objects'][0]['channels'] if c['attr'] == 'rigScale'][0]
        self.assertNotIn('curve', ch)
        self.assertEqual(len(ch['layers']), 1)
        self.assertIn('baseStatic', ch)

    def test_paste_aliased_attr_from_clip(self):
        src, lyr = self._aliased_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        mc.delete(lyr)
        dst = mc.spaceLocator(name='ac_aliasDst')[0]
        mc.aliasAttr('rigScale', dst + '.scaleX')
        clip.apply(atFrame=5, mode='Replace', mapping='Index', layer='From Clip', dests=[dst])
        self.assertTrue(ANIMCLIPCURVE.plug_is_layered(dst, 'rigScale'))
        self.assertTrue(SEARCH.animLayer_contains('ac_aliasLayer', dst, attr='rigScale'))
        self.assertTrue(SEARCH.animLayer_contains('ac_aliasLayer', dst, attr='scaleX'))
        crv = ANIMCLIPCURVE.anim_layer_curve_for_plug('ac_aliasLayer', dst, 'rigScale')
        self.assertTrue(crv)
        self.assertEqual(len(ANIMCLIPCURVE.snapshot(crv)['keys']), 2)
        self.assertEqual(len(self._base_keys(dst, 'rigScale')), 1)

    def _base_keys(self, node, attr):
        base = ANIMCLIPCURVE.anim_layer_curve_for_plug('BaseAnimation', node, attr)
        return ANIMCLIPCURVE.snapshot(base)['keys'] if base else []

    def test_paste_from_clip_keys_base_at_paste_start(self):
        src, lyr = self._layer_only_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        mc.delete(lyr)
        dst = mc.spaceLocator(name='ac_lyrOnlyDst')[0]
        mc.setAttr(dst + '.translateX', 1)
        n = clip.apply(atFrame=12, mode='Replace', mapping='Index', layer='From Clip',
                       dests=[dst])
        self.assertEqual(n, 2)
        for attr, val in (('translateX', 4.0), ('rotateX', 30.0)):
            self.assertTrue(ANIMCLIPCURVE.plug_is_layered(dst, attr))
            keys = self._base_keys(dst, attr)
            self.assertEqual(len(keys), 1)
            self.assertAlmostEqual(keys[0]['time'], 12.0)
            self.assertAlmostEqual(keys[0]['value'], val)
            self.assertEqual(keys[0]['inTangentType'], 'flat')
            self.assertEqual(keys[0]['outTangentType'], 'flat')
        # layer curve landed on the layer, not the base
        layer_curve = ANIMCLIPCURVE.anim_layer_curve_for_plug('ac_onlyLayer', dst, 'translateX')
        self.assertTrue(layer_curve)

    def test_paste_base_key_on_already_layered_dest_lands_on_base(self):
        src, lyr = self._layer_only_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        dst, _l = self._layer_only_src('ac_lyrOnlyDst2')
        self.assertEqual(ANIMCLIPCURVE.anim_layer_base_state(dst, 'translateX'), 'free')
        clip.apply(atFrame=3, mode='Replace', mapping='Index', layer='From Clip', dests=[dst])
        self.assertEqual(ANIMCLIPCURVE.anim_layer_base_state(dst, 'translateX'), 'keyed')
        keys = self._base_keys(dst, 'translateX')
        self.assertEqual([(round(k['time'], 4), k['value']) for k in keys], [(3.0, 4.0)])

    def test_paste_base_key_keeps_keyed_dest_base(self):
        src, lyr = self._layer_only_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        dst = mc.spaceLocator(name='ac_lyrKeyedDst')[0]
        mc.setKeyframe(dst, attribute='translateX', time=0, value=7)
        clip.apply(atFrame=5, mode='Replace', mapping='Index', layer='From Clip', dests=[dst])
        self.assertEqual(ANIMCLIPCURVE.anim_layer_base_state(dst, 'translateX'), 'keyed')
        self.assertEqual([k['value'] for k in self._base_keys(dst, 'translateX')], [7.0])
        # the unkeyed sibling channel still got its base key
        self.assertAlmostEqual(self._base_keys(dst, 'rotateX')[0]['value'], 30.0)

    def test_paste_clip_without_base_static_unchanged(self):
        src, lyr = self._layer_only_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        for c in clip.dat['objects'][0]['channels']:
            c.pop('baseStatic', None)
        mc.delete(lyr)
        dst = mc.spaceLocator(name='ac_lyrNoStaticDst')[0]
        mc.setAttr(dst + '.translateX', 1)
        n = clip.apply(atFrame=0, mode='Replace', mapping='Index', layer='From Clip',
                       dests=[dst])
        self.assertEqual(n, 2)
        self.assertAlmostEqual(ANIMCLIPCURVE.anim_layer_base_static(dst, 'translateX'), 1.0)
        self.assertEqual(self._base_keys(dst, 'translateX'), [])

    def test_paste_base_skips_layer_curves(self):
        src, lyr = self._layered_src()
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        dst = mc.spaceLocator(name='ac_lyrBaseDst')[0]
        n = clip.apply(atFrame=1, mode='Replace', mapping='Index', layer=None, dests=[dst])
        self.assertEqual(n, 1)
        self.assertFalse(ANIMCLIPCURVE.plug_is_layered(dst, 'translateX'))

    def test_v1_clip_pastes_without_animLayers(self):
        src = mc.spaceLocator(name='ac_v1Src')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=2)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        clip.dat.pop('animLayers')
        clip.dat['version'] = 1
        dst = mc.spaceLocator(name='ac_v1Dst')[0]
        for layer in ('From Clip', None):
            n = clip.apply(atFrame=3, mode='Replace', mapping='Index', layer=layer, dests=[dst])
            self.assertEqual(n, 1)

    def test_ensure_anim_layer_override_only_on_create(self):
        add = ANIMCLIPCURVE.ensure_anim_layer('ac_addLayer', override=False)
        self.assertEqual(mc.nodeType(add), 'animLayer')
        self.assertFalse(bool(mc.animLayer(add, q=True, override=True)))
        ovr = ANIMCLIPCURVE.ensure_anim_layer('ac_ovrLayer', override=True)
        self.assertTrue(bool(mc.animLayer(ovr, q=True, override=True)))
        again = ANIMCLIPCURVE.ensure_anim_layer('ac_addLayer', override=True)
        self.assertEqual(again, add)
        self.assertFalse(bool(mc.animLayer(add, q=True, override=True)))

    def test_get_nodes_ignores_selection(self):
        src = mc.spaceLocator(name='ac_hookSrc')[0]
        other = mc.spaceLocator(name='ac_hookOther')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=4)
        mc.setKeyframe(other, attribute='translateX', time=0, value=7)
        mc.select(other)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10, nodes=[src])
        names = [o.get('shortName') for o in clip.dat.get('objects') or []]
        self.assertIn('ac_hookSrc', names)
        self.assertNotIn('ac_hookOther', names)

    def test_apply_dests_uses_given_list(self):
        src = mc.spaceLocator(name='ac_hookApplySrc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=6)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_hookApplyDst')[0]
        decoy = mc.spaceLocator(name='ac_hookApplyDecoy')[0]
        mc.select(decoy)
        n = clip.apply(atFrame=8, mode='Replace', mapping='Index', dests=[dst])
        self.assertGreaterEqual(n, 1)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        self.assertTrue(driver)
        snap = ANIMCLIPCURVE.snapshot(driver)
        by_time = {round(k['time'], 4): k['value'] for k in snap['keys']}
        self.assertAlmostEqual(by_time[8.0], 6.0)
        decoy_driver = ATTR.get_driver(decoy, 'translateX', getNode=True,
                                      skipConversionNodes=True)
        self.assertFalse(decoy_driver)

    def test_apply_empty_dests_does_nothing(self):
        src = mc.spaceLocator(name='ac_hookEmptySrc')[0]
        mc.setKeyframe(src, attribute='translateX', time=0, value=3)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=10)
        dst = mc.spaceLocator(name='ac_hookEmptyDst')[0]
        mc.select(dst)
        n = clip.apply(atFrame=5, mode='Replace', mapping='Index', dests=[])
        self.assertEqual(n, 0)
        driver = ATTR.get_driver(dst, 'translateX', getNode=True, skipConversionNodes=True)
        self.assertFalse(driver)


def _info(short, long_=None, cgmName='', cgmType='', cgmDirection='', cgmNameRoot=None):
    d = {'shortName': short, 'longName': long_ or '|{}'.format(short),
         'cgmName': cgmName, 'cgmType': cgmType, 'cgmDirection': cgmDirection,
         'metaData': {}}
    if cgmNameRoot is not None:  # old (v1/v2) clip infos have no cgmNameRoot key at all
        d['cgmNameRoot'] = cgmNameRoot
    return d


def _rule_pairs(l_src, l_dest):
    """{srcShort-or-index: (destShort, rule)}; src index keys avoid duplicate-name collisions."""
    d_pairs = ANIMCLIPDAT._auto_pair(l_src, l_dest)
    return dict((i, (l_dest[j]['longName'], rule)) for i, (j, rule) in d_pairs.items())


class Test_autoMapping(unittest.TestCase):
    """Auto mapping core on dict fixtures (no scene nodes)."""

    def setUp(self):
        cgmGEN._reloadMod(ANIMCLIPDAT)
        ANIMCLIPDAT.reload_dependencies()

    def test_swap_side_name_whole_tokens(self):
        swap = ANIMCLIPDAT._swap_side_name
        self.assertEqual(swap('R__signEnd_ikBezier_anim'), 'L__signEnd_ikBezier_anim')
        self.assertEqual(swap('outer_R_arm_anim'), 'outer_L_arm_anim')
        self.assertEqual(swap('Rig_Lever_anim'), 'Rig_Lever_anim')
        self.assertEqual(swap('center_anim'), 'center_anim')

    def test_side_swap_not_index(self):
        src = [_info('R_a_anim'), _info('R_b_anim'), _info('R_c_anim')]
        dest = [_info('L_c_anim'), _info('L_a_anim'), _info('L_b_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|L_a_anim', 'sideSwap'))
        self.assertEqual(got[1], ('|L_b_anim', 'sideSwap'))
        self.assertEqual(got[2], ('|L_c_anim', 'sideSwap'))

    def test_exact_name_wins_over_side_swap(self):
        src = [_info('R_a_anim'), _info('L_a_anim')]
        dest = [_info('L_a_anim'), _info('R_a_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|R_a_anim', 'name'))
        self.assertEqual(got[1], ('|L_a_anim', 'name'))

    def test_whole_set_swap_still_fires(self):
        src = [_info('R__signEnd_ikBezier_anim'), _info('R__signStart_ikBezier_anim')]
        dest = [_info('L__signStart_ikBezier_anim'), _info('L__signEnd_ikBezier_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|L__signEnd_ikBezier_anim', 'sideSwap'))
        self.assertEqual(got[1], ('|L__signStart_ikBezier_anim', 'sideSwap'))

    def test_two_sided_rig_renamed_side_not_swapped(self):
        # dest has both sides; R_c was renamed to R_x on the dest. R side matches by name
        # (R_a, R_b), so R_c must not be swapped onto the real L_c.
        src = [_info('R_a_anim'), _info('R_b_anim'), _info('R_c_anim')]
        dest = [_info('L_a_anim'), _info('L_b_anim'), _info('L_c_anim'),
                _info('R_a_anim'), _info('R_b_anim'), _info('R_x_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|R_a_anim', 'name'))
        self.assertEqual(got[1], ('|R_b_anim', 'name'))
        self.assertNotIn(2, got)

    def test_two_sided_rig_renamed_side_pairs_same_side_identity(self):
        src = [_info('R_a_anim'), _info('R_c_anim', cgmName='c', cgmType='anim',
                                        cgmDirection='right')]
        dest = [_info('L_a_anim'), _info('L_c_anim', cgmName='c', cgmType='anim',
                                         cgmDirection='left'),
                _info('R_a_anim'), _info('R_x_anim', cgmName='c', cgmType='anim',
                                         cgmDirection='right')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|R_a_anim', 'name'))
        self.assertEqual(got[1], ('|R_x_anim', 'identity'))

    def test_duplicate_short_names_use_long_name(self):
        src = [_info('R_signStart_fk_anim', '|rig|arrowSign|R_signStart_fk_anim'),
               _info('R_signStart_fk_anim', '|rig|orderSign|R_signStart_fk_anim')]
        dest = [_info('L_signStart_fk_anim', '|rig|orderSign|L_signStart_fk_anim'),
                _info('L_signStart_fk_anim', '|rig|arrowSign|L_signStart_fk_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|rig|arrowSign|L_signStart_fk_anim', 'sideSwap'))
        self.assertEqual(got[1], ('|rig|orderSign|L_signStart_fk_anim', 'sideSwap'))

    def test_duplicate_names_without_long_match_flag_order(self):
        src = [_info('R_x_anim', '|a|R_x_anim'), _info('R_x_anim', '|b|R_x_anim')]
        dest = [_info('L_x_anim', '|c|L_x_anim'), _info('L_x_anim', '|d|L_x_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0][1], 'order')
        self.assertEqual(got[1][1], 'order')

    def test_block_reorder_pairs_by_name_not_position(self):
        names = ['R_signStart_fk_anim', 'R_sign_1_fk_anim', 'R_hang_1_fk_anim', 'R_hang_2_fk_anim']
        src = [_info(n) for n in names]
        dest = [_info(_n) for _n in ('L_hang_2_fk_anim', 'L_signStart_fk_anim',
                                     'L_hang_1_fk_anim', 'L_sign_1_fk_anim')]
        got = _rule_pairs(src, dest)
        for i, n in enumerate(names):
            self.assertEqual(got[i], ('|' + n.replace('R_', 'L_', 1), 'sideSwap'))

    def test_identity_pairs_renamed_control(self):
        src = [_info('R_signStart_fk_anim', cgmName='signStart', cgmType='anim',
                     cgmDirection='right'),
               _info('R_sign_1_fk_anim', cgmName='sign', cgmType='anim', cgmDirection='right')]
        dest = [_info('L_arrowSign_1_fk_anim', cgmName='sign', cgmType='anim',
                      cgmDirection='left'),
                _info('L_arrowSignStart_fk_anim', cgmName='signStart', cgmType='anim',
                      cgmDirection='left')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|L_arrowSignStart_fk_anim', 'identity'))
        self.assertEqual(got[1], ('|L_arrowSign_1_fk_anim', 'identity'))

    def test_order_fallback_only_when_leftover_counts_match(self):
        src = [_info('R_a_anim'), _info('foo_anim'), _info('bar_anim')]
        dest = [_info('L_a_anim'), _info('baz_anim'), _info('qux_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[1], ('|baz_anim', 'order'))
        self.assertEqual(got[2], ('|qux_anim', 'order'))
        dest = [_info('L_a_anim'), _info('baz_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got, {0: ('|L_a_anim', 'sideSwap')})

    def test_summary_splits_counts_by_rule(self):
        txt = ANIMCLIPDAT._mapping_summary('Auto', 3, 3, ['name', 'sideSwap', 'order'])
        self.assertEqual(txt, 'Auto | 3 matched: 1 name, 1 sideSwap, 0 identity, '
                              '1 order-fallback | 0 missed')

    # --- name root (cgmNameRoot, e.g. Paul_L_arm_fk_anim) ---
    def test_nameRoot_old_clip_pairs_rooted_dest_by_strip(self):
        src = [_info('L_arm_fk_anim'), _info('R_arm_fk_anim')]  # old clip: no cgmNameRoot key
        dest = [_info('Paul_R_arm_fk_anim', cgmNameRoot='Paul'),
                _info('Paul_L_arm_fk_anim', cgmNameRoot='Paul')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|Paul_L_arm_fk_anim', 'nameRootStrip'))
        self.assertEqual(got[1], ('|Paul_R_arm_fk_anim', 'nameRootStrip'))

    def test_nameRoot_same_root_wins_among_characters(self):
        src = [_info('Paul_L_arm_fk_anim', cgmNameRoot='Paul')]
        dest = [_info('Bob_L_arm_fk_anim', cgmNameRoot='Bob'),
                _info('Paul_L_arm_fk_anim', cgmNameRoot='Paul')]
        self.assertEqual(_rule_pairs(src, dest), {0: ('|Paul_L_arm_fk_anim', 'name')})

    def test_nameRoot_identityRoot_disambiguates_renamed_control(self):
        src = [_info('Paul_L_a_anim', cgmName='sign', cgmType='anim', cgmDirection='left',
                     cgmNameRoot='Paul')]
        dest = [_info('Bob_L_b_anim', cgmName='sign', cgmType='anim', cgmDirection='left',
                      cgmNameRoot='Bob'),
                _info('Paul_L_b_anim', cgmName='sign', cgmType='anim', cgmDirection='left',
                      cgmNameRoot='Paul')]
        self.assertEqual(_rule_pairs(src, dest), {0: ('|Paul_L_b_anim', 'identityRoot')})

    def test_nameRoot_cross_character_pairs_by_strip(self):
        src = [_info('Paul_L_arm_fk_anim', cgmNameRoot='Paul'),
               _info('Paul_R_arm_fk_anim', cgmNameRoot='Paul')]
        dest = [_info('Bob_L_arm_fk_anim', cgmNameRoot='Bob'),
                _info('Bob_R_arm_fk_anim', cgmNameRoot='Bob')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|Bob_L_arm_fk_anim', 'nameRootStrip'))
        self.assertEqual(got[1], ('|Bob_R_arm_fk_anim', 'nameRootStrip'))

    def test_nameRoot_mirror_left_to_right(self):
        src = [_info('Paul_L_arm_fk_anim', cgmNameRoot='Paul')]
        dest = [_info('Paul_R_arm_fk_anim', cgmNameRoot='Paul')]
        self.assertEqual(_rule_pairs(src, dest), {0: ('|Paul_R_arm_fk_anim', 'sideSwap')})
        # old clip (no root) mirrored onto a rooted rig
        src = [_info('L_arm_fk_anim')]
        self.assertEqual(_rule_pairs(src, dest), {0: ('|Paul_R_arm_fk_anim', 'sideSwapRootStrip')})

    def test_nameRoot_strip_swap_keeps_sideSwap_guard(self):
        # R_a hits by exact name, so the renamed R_c must not be swapped onto the stripped L_c
        src = [_info('R_a_anim'), _info('R_c_anim')]
        dest = [_info('Paul_L_c_anim', cgmNameRoot='Paul'), _info('R_a_anim'),
                _info('R_x_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got[0], ('|R_a_anim', 'name'))
        self.assertNotEqual(got.get(1, (None,))[0], '|Paul_L_c_anim')

    def test_nameRoot_identity_keys(self):
        info = _info('Paul_L_a_anim', cgmName='a', cgmType='anim', cgmDirection='left',
                     cgmNameRoot='Paul')
        self.assertEqual(ANIMCLIPDAT._identity_keys(info), ('a', 'anim', 'left'))
        self.assertEqual(ANIMCLIPDAT._identity_keys(info, withRoot=True),
                         ('Paul', 'a', 'anim', 'left'))
        info.pop('cgmNameRoot')
        self.assertEqual(ANIMCLIPDAT._identity_keys(info, withRoot=True), '')
        self.assertEqual(ANIMCLIPDAT._identity_keys(info), ('a', 'anim', 'left'))

    def test_nameRoot_none_anywhere_uses_only_legacy_rules(self):
        src = [_info('R_a_anim'), _info('foo_anim'), _info('bar_anim')]
        dest = [_info('L_a_anim'), _info('baz_anim'), _info('qux_anim')]
        got = _rule_pairs(src, dest)
        self.assertEqual(got, {0: ('|L_a_anim', 'sideSwap'), 1: ('|baz_anim', 'order'),
                               2: ('|qux_anim', 'order')})
        self.assertTrue(set(r for _d, r in got.values()) <= set(ANIMCLIPDAT._l_autoRules))
        # explicit empty roots behave the same as missing keys
        src = [_info(s['shortName'], cgmNameRoot='') for s in src]
        dest = [_info(d['shortName'], cgmNameRoot='') for d in dest]
        self.assertEqual(_rule_pairs(src, dest), got)

    def test_scene_auto_preview_reports_rules(self):
        mc.file(new=True, f=True)
        src = [mc.spaceLocator(name='ac_auto_R_a_anim')[0], mc.spaceLocator(name='ac_auto_R_b_anim')[0]]
        for s in src:
            mc.setKeyframe(s, attribute='translateX', time=0, value=1)
        mc.select(src)
        clip = ANIMCLIPDAT.AnimClip()
        clip.get(start=0, end=5)
        d_b = mc.spaceLocator(name='ac_auto_L_b_anim')[0]
        d_a = mc.spaceLocator(name='ac_auto_L_a_anim')[0]
        pairs, nHit, rules = ANIMCLIPDAT._preview_mapping_ruled(
            clip.dat['objects'], 'Auto', '', dests=[d_b, d_a])
        self.assertEqual(nHit, 2)
        self.assertEqual(rules, ['sideSwap', 'sideSwap'])
        self.assertEqual([p[1] for p in pairs], ['ac_auto_L_a_anim', 'ac_auto_L_b_anim'])
