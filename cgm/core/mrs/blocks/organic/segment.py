"""
------------------------------------------
cgm.core.mrs.blocks.simple.torso
Author: Josh Burton
email: cgmonks.info@gmail.com

Website : https://github.com/jjburton/cgmTools/wiki
------------------------------------------

================================================================
"""
__MAYALOCAL = 'SEGMENT'

# From Python =============================================================
import copy
import re
import pprint
import time
import os

#>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
import logging
import importlib
logging.basicConfig()
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

log.debug("load...")
# From Maya =============================================================
import maya.cmds as mc

# From Red9 =============================================================
#from Red9.core import Red9_Meta as r9Meta
#r9Meta.cleanCache()#<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<< TEMP!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

import cgm.core.cgm_General as cgmGEN

#from cgm.core.rigger import ModuleShapeCaster as mShapeCast

#import cgm.core.cgmPy.os_Utils as cgmOS
import cgm.core.cgmPy.path_Utils as cgmPATH
import cgm.core.mrs.assets as MRSASSETS
path_assets = cgmPATH.Path(MRSASSETS.__file__).up().asFriendly()

import cgm.core.mrs.lib.ModuleControlFactory as MODULECONTROL
import cgm.core.lib.math_utils as MATH
import cgm.core.lib.transform_utils as TRANS
import cgm.core.lib.distance_utils as DIST
import cgm.core.lib.attribute_utils as ATTR
import cgm.core.tools.lib.snap_calls as SNAPCALLS
import cgm.core.classes.NodeFactory as NODEFACTORY
from cgm.core import cgm_RigMeta as cgmRigMeta
import cgm.core.lib.list_utils as LISTS
import cgm.core.lib.nameTools as NAMETOOLS
#import cgm.core.lib.name_utils as CORENAMES
from cgm.core.lib import string_utils as CORESTRING
#import cgm.core.rig.create_utils as RIGCREATE
import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES

#Prerig handle making. refactor to blockUtils
import cgm.core.lib.snap_utils as SNAP
#import cgm.core.lib.rayCaster as RAYS
import cgm.core.lib.rigging_utils as CORERIG
import cgm.core.lib.curve_Utils as CURVES
import cgm.core.rig.constraint_utils as RIGCONSTRAINT
import cgm.core.lib.constraint_utils as CONSTRAINT
import cgm.core.lib.position_utils as POS
import cgm.core.rig.joint_utils as JOINT
import cgm.core.rig.ik_utils as IK
import cgm.core.rig.bezier_utils as RIGBEZIER
import cgm.core.mrs.lib.block_utils as BLOCKUTILS
import cgm.core.mrs.lib.builder_utils as BUILDUTILS
import cgm.core.cgm_RigMeta as cgmRIGMETA
#import cgm.core.rig.skin_utils as CORESKIN
import cgm.core.mrs.lib.rigShapes_utils as RIGSHAPES
import cgm.core.mrs.lib.rigFrame_utils as RIGFRAME
import cgm.core.mrs.lib.bezier_ik_block_utils as BEZIERIKBLOCK
import cgm.core.mrs.lib.shared_dat as BLOCKSHARE
#from cgm.core.lib import locator_utils as LOC
import cgm.core.mrs.lib.post_utils as MRSPOST
import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES

#for m in RIGSHAPES,CURVES,BUILDUTILS,RIGCONSTRAINT,MODULECONTROL,RIGFRAME:
#    reload(m)
    
# From cgm ==============================================================
from cgm.core import cgm_Meta as cgmMeta

#=============================================================================================================
#>> Block Settings
#=============================================================================================================
__version__ = cgmGEN.__RELEASESTRING
__autoForm__ = False
__dimensions = [15.2, 23.2, 19.7]#...cm
__menuVisible__ = True
__sizeMode__ = 'castNames'

#__baseSize__ = 1,1,10

__l_rigBuildOrder__ = ['rig_dataBuffer',
                       'rig_skeleton',
                       'rig_shapes',
                       'rig_controls',
                       'rig_frame',
                       'rig_followParentBankSetup',
                       'rig_segments',
                       'rig_inflate',
                       'rig_cleanUp']


d_wiring_skeleton = {'msgLists':['moduleJoints','skinJoints']}
d_wiring_prerig = {'msgLinks':['moduleTarget','prerigNull','noTransPrerigNull','prerigStuff'],
                   'msgLists':['prerigHandles'],
                   'optional':['prerigStuff']}
d_wiring_form = {'msgLinks':['formNull','prerigLoftMesh','noTransFormNull','formStuff'],
                 'msgLists':['formHandles'],
                 'optional':['formStuff']}

_d_attrStateOn = {0:[],
                  1:[],
                  2:[],
                  3:[],
                  4:[]}

_d_attrStateOff = {0:[],
                   1:[],
                   2:[],
                   3:[],
                   4:[]}

d_attrStateMask = {'define':['baseSizeX','baseSizeY','baseSizeZ'],
                   'form':['formEndAim','loftShape',
                           'loftShapeEnd','loftShapeStart'],
                   'prerig':['buildEnd'],
                   'skeleton':['numJoints','skeletonMode'],
                   'squashStretch':['squashSkipAim','segmentStretchBy'],
                   'space':['ikBaseDynParentMode','ikMidDynParentMode','ikMidDynScaleMode'],
                   'rig':['segmentType','special_swim','ikEndShape','ikSplineAimEnd','ikSplineTwistEndConnect','ikSplineExtendEnd','ikSplineParentSegEnd','ikMidSetup','ikMidControlNum','ikSplineTwistAxis',
                          'ikSplineTwistUpStart','ikSplineTwistUpEnd',
                          'ribbonExtendEnds','ribbonAttachEndsToInfluence','reverseSetup',
                          'ikBaseExtend','ikEndExtend','ikEndLever','followParentBank','ikSplineBezierMode',
                          'ikBezierControlShape',]}

l_createUI_attrs = ['attachPoint','attachIndex','nameIter','numControls','numJoints','buildEnd',
                    'addCog','addPivot','followParentBank','numSubShapers','segmentType',
                    'loftSetup','scaleSetup','loftShape',
                    'numControls',
                    'numSubShapers',
                    'reverseSetup',
                    'ikSetup','segmentStretchBy','ikSplineBezierMode','ikBezierControlShape',
                    'ribbonExtendEnds','ribbonAttachEndsToInfluence',
                    'root_dynParentMode',
                    'root_dynParentScaleMode','squashSkipAim',
                    'dynParentMode','dynParentScaleMode',
                    ]
#>>>Profiles =====================================================================================================
d_build_profiles = {
    'unityLow':{'default':{'numJoints':3,
                           'numControls':3},
                   },
    'unityMed':{'default':{'numJoints':6,
                          'numControls':4},
               'spineUp':{'numJoints':4,
                          'numControls':4},
               'spineFwd':{'numJoints':4,
                          'numControls':4},               
               'earUp':{'numJoints':4,
                        'numControls':4}},
    'unityToon':{'default':{'squashMeasure':'arcLength',
                            'squash':'simple',
                            'scaleSetup':True,
                            'squashSkipAim':False,
                            }},
    'unityHigh':{'default':{'numJoints':4,
                            'numControls':4},
                 'spine':{'numJoints':6,
                          'numControls':4}},
    
    'feature':{'default':{'numJoints':9,
                          'numControls':5}}}

d_block_profiles = {
    'simple':{'numShapers':2,
              'numSubShapers':3,
              'addCog':False,
              'loftSetup':'default',
              'loftShape':'square',
              'ikSetup':'ribbon',
              'ikBase':'cube',
              'ikEnd':'helper',
              'ikEndShape':'cube',
              'cgmName':'simple',
              'nameIter':'seg',
              'numControls':4,
              'numJoints':6,
              'nameList':['start','end'],
              'buildEnd':'dag',
              'squash':'both',
              'squashExtraControl':True,
              'squashMeasure':'pointDist',
              'squashFactorMax':1.0,
              'squashFactorMin':0,
              'ribbonAim':'stable',
              #'shapersAim':'toEnd',
              'settingsPlace':'end',
              'baseAim':[0,1,0],
              'shapeDirection':'y+',
              #'baseUp':[0,0,-1],
              'baseDat':{'rp':[0,0,-1],'up':[0,0,-1],'lever':[0,-1,0]},
              'baseSize':[30,15,76]},
    'dangleBit':
    {'addCog': False,
    'addPivot': 'none',
    'attachIndex': 0,
    'attachPoint': 'closest',
    'castVector': 'up',
    'cgmName': 'dangle',
    'ikBase': 'cube',
    'ikEnd':'helper',    
    'ikEndShape': 'cube',
    'ikOrientToWorld': True,
    'ikSetup': 'ribbon',
    'loftList_0': 'circle',
    'loftList_1': 'circle',
    'loftList_2': 'circle',
    'loftSetup': 'default',
    'loftShape': 'circle',
    'nameList':['dangleStart','dangleEnd'],
    'nameList_0': 'dangleStart',
    'nameList_1': 'dangleEnd',
    'numControls': 3,
    'numJoints': 3,
    'numShapers': 3,
    'numSpacePivots': 2,
    'numSubShapers': 3,
    'numSubShapers_0': 3,
    'numSubShapers_1': 3,
    'parentToDriver': True,
    'proxyDirect': True,
    'proxyGeoRoot': 'loft',
    'ribbonAim': 'stable',
    'ribbonConnectBy': 'constraint',
    'ribbonParam': 'blend',
    'scaleSetup': True,
    'ikMidSetup': 'prntConstraint',
    'segmentType': 'parent',
    'settingsDirection': 'up',
    'settingsPlace': 'end',
    'shapeDirection': 'y+',
    'shapersAim': 'toEnd',
    'spaceSwitch_direct': False,
    'spaceSwitch_fk': False,
    'special_swim': 'none',
    'squash': 'simple',
    'squashExtraControl': True,
    'squashFactorMax': 1.0,
    'squashFactorMin': 0.0,
    'squashMeasure': 'arcLength'},
    'tailFin':
    {'addCog': False,
     'addPivot': 'none',
     'attachIndex': 0,
     'attachPoint': 'closest',
     'castVector': 'up',
     'cgmName': 'tail_fin',
     'ikBase': 'cube',
     'ikEnd':'helper',     
     'ikEndShape': 'cube',
     'ikOrientToWorld': True,
     'ikSetup': 'spline',
     'loftList_0': 'circle',
     'loftList_1': 'circle',
     'loftList_2': 'circle',
     'loftSetup': 'default',
     'loftShape': 'circle',
     'nameList_0': 'finStart',
     'nameList_1': 'finEnd',
     'numControls': 3,
     'numJoints': 3,
     'numShapers': 3,
     'numSpacePivots': 2,
     'numSubShapers': 3,
     'numSubShapers_0': 3,
     'numSubShapers_1': 3,
     'parentToDriver': True,
     'proxyDirect': True,
     'proxyGeoRoot': 'loft',
     'ribbonAim': 'stable',
     'ribbonConnectBy': 'constraint',
     'ribbonParam': 'blend',
     'scaleSetup': True,
     'ikMidSetup': 'prntConstraint',
     'segmentType': 'parent',
     'settingsDirection': 'up',
     'settingsPlace': 'end',
     'shapeDirection': 'y+',
     'shapersAim': 'toEnd',
     'spaceSwitch_direct': False,
     'spaceSwitch_fk': False,
     'special_swim': 'none',
     'squash': 'simple',
     'squashExtraControl': True,
     'squashFactorMax': 1.0,
     'squashFactorMin': 0.0,
     'squashMeasure': 'arcLength'},
    'whisker':
    {'addCog': False,
     'addPivot': 'none',
     'attachIndex': 0,
     'attachPoint': 'closest',
     'castVector': 'up',
     'cgmName': 'whisker',
     'ikBase': 'cube',
     'ikEnd': 'tipEnd',
     'ikOrientToWorld': True,
     'ikSetup': 'ribbon',
     'jointRadius': 1.0 / BLOCKSHARE.f_jointRadiusAutoDivisor,
     'loftList_0': 'wideDown',
     'loftList_1': 'squircleDiamond',
     'loftList_2': 'squircleDiamond',
     'loftList_3': 'circle',
     'loftSetup': 'loftList',
     'loftShape': 'wideDown',
     'nameList_0': 'base',
     'nameList_1': 'tip',
     'numControls': 3,
     'numJoints': 3,
     'numShapers': 4,
     'numSpacePivots': 2,
     'numSubShapers': 0,
     'numSubShapers_0': 0,
     'numSubShapers_1': 0,
     'numSubShapers_2': 0,
     'parentToDriver': False,
     'proxyDirect': True,
     'proxyGeoRoot': 'loft',
     'ribbonAim': 'stable',
     'ribbonConnectBy': 'constraint',
     'ribbonParam': 'blend',
     'scaleSetup': True,
     'ikMidSetup': 'prntConstraint',
     'segmentType': 'parent',
     'settingsDirection': 'up',
     'settingsPlace': 'end',
     'shapeDirection': 'z+',
     'shapersAim': 'chain',
     'spaceSwitch_direct': False,
     'spaceSwitch_fk': False,
     'special_swim': 'none',
     'squash': 'none',
     'squashExtraControl': True,
     'squashFactorMax': 1.0,
     'squashFactorMin': 0.25,
     'squashMeasure': 'arcLength'},
    
    'tailCat':
    {'addCog': False,
     'addPivot': 'none',
     'attachIndex': 0,
     'attachPoint': 'closest',
     'castVector': 'up',
     'cgmName': 'tail',
     'ikBase': 'simple',
     'ikEnd': 'tipEnd',
     'ikOrientToWorld': True,
     'ikSetup': 'spline',
     'loftList_0': 'circle',
     'loftList_1': 'circle',
     'loftList_2': 'circle',
     'loftSetup': 'default',
     'loftShape': 'circle',
     'nameList_0': 'tailBase',
     'nameList_1': 'tailTip',
     'numControls': 5,
     'numJoints': 5,
     'numShapers': 5,
     'numSpacePivots': 2,
     'numSubShapers': 1,
     'numSubShapers_0': 1,
     'numSubShapers_1': 1,
     'numSubShapers_2': 1,
     'numSubShapers_3': 1,
     'numSubShapers_4': 1,
     'numSubShapers_5': 1,
     'parentToDriver': False,
     'proxyDirect': False,
     'proxyGeoRoot': 'loft',
     'ribbonAim': 'stable',
     'ribbonConnectBy': 'constraint',
     'ribbonParam': 'blend',
     'scaleSetup': True,
     'ikMidSetup': 'prntConstraint',
     'segmentType': 'ribbon',
     'settingsDirection': 'up',
     'settingsPlace': 'end',
     'shapeDirection': 'z-',
     'shapersAim': 'chain',
     'spaceSwitch_direct': False,
     'spaceSwitch_fk': False,
     'special_swim': 'none',
     'squash': 'simple',
     'nameList':['tailStart','tailEnd'],     
     'squashExtraControl': True,
     'squashFactorMax': 1.0,
     'squashFactorMin': 1.0,
     'squashMeasure': 'arcLength'},    
    
    'earUp':{'attachPoint':'closest',
             'numShapers':2,
             'numSubShapers':3,
             'addCog':False,
             'side':'right',
             'cgmName':'ear',
             'loftShape':'wideDown',
             'loftSetup':'default',
             'ikSetup':'ribbon',
             'ikBase':'simple',
             'ikEnd':'tipEnd',
             'nameIter':'ear',
             'nameList':['earBase','earTip'],
             'squash':'both',
             'squashExtraControl':True,
             'squashMeasure':'pointDist',
             'squashFactorMax':1.0,
             'squashFactorMin':.25,
             'ribbonAim':'stable',
             'shapersAim':'chain',
             'shapeDirection':'y+',
             'proxyGeoRoot':0,
             'baseAim':[0,1,0],
             'baseUp':[0,1,0],
             'baseDat':{'rp':[0,0,-1],'up':[0,0,-1],'lever':[0,-1,0]},
             'baseSize':[10,10,20],
             },
    'headToon':{'attachPoint':'closest',
             'numShapers':3,
             'numSubShapers':4,
             'addCog':False,
             'cgmName':'head',
             'loftShape':'circle',
             'loftSetup':'default',
             'ikSetup':'ribbon',
             'ikBase':'simple',
             'ikEnd':'tipMid',
             'ikEndExtend':True,
             'nameIter':'head',
             'nameList':['headStart','headEnd'],
             'ikMidSetup':'none',
             'squash':'both',
             'squashExtraControl':True,
             'squashMeasure':'arcLength',
             'squashFactorMax':1.0,
             'squashFactorMin':1.0,
             'ribbonAim':'stable',
             'shapersAim':'chain',
             'shapeDirection':'y+',
             'baseDat':{'rp':[0,0,-1],'up':[0,0,-1],'lever':[0,-1,0]},
             'baseSize':[10,10,20],
             },       
    'earUp':{'attachPoint':'closest',
             'numShapers':2,
             'numSubShapers':3,
             'addCog':False,
             'side':'right',
             'cgmName':'ear',
             'loftShape':'wideDown',
             'loftSetup':'default',
             'ikSetup':'ribbon',
             'ikBase':'simple',
             'ikEnd':'tipEnd',
             'nameIter':'ear',
             'nameList':['earBase','earTip'],
             'squash':'both',
             'squashExtraControl':True,
             'squashMeasure':'pointDist',
             'squashFactorMax':1.0,
             'squashFactorMin':.25,
             'ribbonAim':'stable',
             'shapersAim':'chain',
             'shapeDirection':'y+',
             'proxyGeoRoot':0,
             'baseAim':[0,1,0],
             'baseUp':[0,1,0],
             'baseDat':{'rp':[0,0,-1],'up':[0,0,-1],'lever':[0,-1,0]},
             'baseSize':[10,10,20],
             },    

    'tail':{'attachPoint':'closest',
            'numShapers':5,
            'addCog':False,
            'cgmName':'tail',
            'loftShape':'wideDown',
            'loftSetup':'default',
            'ikSetup':'spline',
            'ikBase':'simple',
            'ikEnd':'tipEnd',            
            'nameIter':'tail',
            'numControls':6,
            'numJoints':8,
            'nameList':['tailBase','tailTip'],
            'squash':'both',
            'squashExtraControl':True,
            'squashMeasure':'pointDist',
            'squashFactorMax':1.0,
            'squashFactorMin':.25,
            'ribbonAim':'stable',
            'shapersAim':'chain',
            'settingsPlace':'end',
            'segmentType':'spline',
            'baseAim':[0,0,-1],
            'baseUp':[0,1,0],
            'shapeDirection':'z-',
            'baseDat':{'rp':[0,1,0],'up':[0,1,0],'lever':[0,0,1]},
            'baseSize':[14,9,76],
            },
    
    'tentacle':{'attachPoint':'closest',
                'numShapers':4,
                'addCog':False,
                'cgmName':'tentacle',
                'loftShape':'wideDown',
                'loftSetup':'loftList',
                'loftList':['wideDown','squircleDiamond','squircleDiamond','circle'],
                'ikSetup':'spline',
                'ikBase':'simple',
                'ikEnd':'tipEnd',            
                'nameIter':'tentacle',
                'numControls':6,
                'numJoints':9,
                'nameList':['base','tip'],
                'squash':'both',
                'squashExtraControl':True,
                'squashMeasure':'pointDist',
                'squashFactorMax':1.0,
                'squashFactorMin':.25,
                'ribbonAim':'stable',
                'shapersAim':'chain',
                'baseAim':[0,0,1],
                'baseUp':[0,1,0],
                'shapeDirection':'z+',                
                'settingsPlace':'end',
                'baseDat':{'rp':[0,1,0],'up':[0,1,0],'lever':[0,0,-1]},
                'baseSize':[14,9,76],
                },
    'spineSwim':{'numShapers':4,
                 'numSubShapers':2,
                 'addCog':True,
                 'loftSetup':'loftList',
                 'loftList':['wideUp','circle','wideDown','wideDown'],             
                 'loftShape':'circle',
                 'ikSetup':'ribbon',
                 'ikBase':'head',
                 'ikEnd':'tipBase',             
                 'cgmName':'spine',
                 'nameIter':'spine',
                 'nameList':['head','tail'],
                 'numControls':4,
                 'squash':'simple',
                 'squashExtraControl':True,
                 'squashMeasure':'arcLength',
                 'squashFactorMax':1.0,
                 'squashFactorMin':1.0,
                 'ribbonAim':'stable',
                 'shapersAim':'toEnd',
                 'segmentType':'ribbon',
                 'settingsPlace':'cog',
                 'shapeDirection':'z-',
                 'special_swim':'wave',
                 'numJoints':8,
                 'baseAim':[0,0,1],
                 #'baseUp':[0,0,-1],
                 'baseDat':{'rp':[0,1,0],'up':[0,1,0],'lever':[0,0,-1]},
                 'baseSize':[30,15,76]},    
    
    'spineFwd':{'numShapers':4,
             'numSubShapers':2,
             'addCog':True,
             'loftSetup':'loftList',
             'loftList':['wideUp','circle','wideDown','wideDown'],             
             'loftShape':'circle',
             'ikSetup':'ribbon',
             'ikBase':'hips',
             'ikEnd':'tipMid',             
             'cgmName':'spine',
             'nameIter':'spine',
             'nameList':['pelvis','chest'],
             'numControls':4,
             'squash':'none',
             'squashExtraControl':True,
             'squashMeasure':'arcLength',
             'squashFactorMax':1.0,
             'squashFactorMin':0,
             'ribbonAim':'stable',
             'shapersAim':'toEnd',
             'settingsPlace':'cog',
             'shapeDirection':'z+',
             'baseAim':[0,0,1],
             #'baseUp':[0,0,-1],
             'baseDat':{'rp':[0,1,0],'up':[0,1,0],'lever':[0,0,-1]},
             'baseSize':[30,15,76]},
    
    'spineUp':{'numShapers':5,
             'numSubShapers':1,
             'addCog':True,
             'loftSetup':'loftList',
             'loftList':['circle','wideUp','circle','wideUp','circle'],
             
             'loftShape':'circle',
             'ikSetup':'ribbon',
             'ikBase':'hips',
             'ikEnd':'tipMid',             
             'cgmName':'spine',
             'nameIter':'spine',
             'nameList':['pelvis','chest'],
             'numControls':4,
             'squash':'none',
             'squashExtraControl':True,
             'squashMeasure':'arcLength',
             'squashFactorMax':1.0,
             'squashFactorMin':0,
             'ribbonAim':'stable',
             'shapersAim':'toEnd',
             'settingsPlace':'cog',
             'shapeDirection':'y+',             
             'baseAim':[0,1,0],
             #'baseUp':[0,0,-1],
             'baseDat':{'rp':[0,0,-1],'up':[0,0,-1],'lever':[0,-1,0]},
             'baseSize':[30,15,76]},

    'tongue':{'attachPoint':'closest',
              'numShapers':2,
              'numSubShapers':2,
              'addCog':False,
              'cgmName':'tongue',
              'loftShape':'wideDown',
              'loftSetup':'default',
              'ikSetup':'ribbon',
              'ikBase':'base',
              'ikEnd':'tip',
              'nameIter':'tongue',
              'nameList':['tongueBase','tongueTip'],
              'numControls':4,
              'numJoints':5,
              'ikMidSetup':'cubicTrack',
              'ikSetup':'spline',
              'segmentType':'ribbonLive',
              'scaleSetup':True,
              'squash':'simple',
              'segmentStretchBy':'scale',
              'squashExtraControl':True,
              'squashMeasure':'arcLength',
              'squashFactorMode':'blendDown',
              'squashFactorMax':1.0,
              'squashFactorMin':.5,
              'squashSkipAim':False}}


#>>>Attrs =====================================================================================================
l_attrsStandard = ['side',
                   'position',
                   'baseUp',
                   'baseAim',
                   'addCog',
                   'castVector',
                   #'hasRootJoint',
                   'nameList',
                   'attachPoint',
                   'attachIndex',
                   'jointRadius',                   
                   'loftSides',
                   'loftDegree',
                   'loftList',
                   'loftSplit',
                   'loftShape',
                   'ikSetup',
                   'nameIter',
                   'numControls',
                   'numShapers',
                   'numJoints',
                   'ikOrientToWorld',
                   'ikDynParentMode',
                   'ikBaseDynParentMode',
                   #'buildProfile',
                   'blockProfile',
                   'parentToDriver',
                   'numSpacePivots',                   
                   'scaleSetup',
                   'offsetMode',
                   'ribbonParam',
                   'proxyDirect',
                   'proxyGeoRoot',
                   'proxyHardenEdge',
                   'meshBuild',
                   'shapeDirection',
                   #'settingsPlace',
                   'spaceSwitch_direct',
                   'spaceSwitch_fk',
                   'visRotatePlane',
                   'visProximityMode',
                   'visLabels',
                   'visJointHandle',
                   'root_dynParentMode',
                   'root_dynParentScaleMode',
                   'ribbonAttachEndsToInfluence',
                   'controlOffsetMult',
                   'squashFactorMode',
                   'squashInflateFactorMin',
                   'squashInflateFactorMax',
                   'squashInflateFactorMode',
                   'squashInflateControl',
                   'settingsDirection',
                   'skeletonMode',
                   'moduleTarget']

d_attrsToMake = {'visMeasure':'bool',
                 'followParentBank':'bool',
                 'buildEnd':'dag:joint',
                 'proxyShape':'cube:sphere:cylinder',
                 'numSubShapers':'int',
                 'squashMeasure' : 'none:arcLength:pointDist',
                 'squash' : 'none:simple:single:both',
                 'squashExtraControl' : 'bool',
                 'squashInflateControl' : 'bool',
                 'squashFactorMax':'float',
                 'squashFactorMin':'float',
                 'squashInflateFactorMax':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMax'),
                 'squashInflateFactorMin':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMin'),
                 'squashInflateFactorMode':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMode'),
                 'formAim':'none:simple:chain',
                 'shapersAim':'none:chain:orientToHandle',
                 'shapersAimUp':'none:handle:blockOrient',
                 'squashSkipAim':'bool',
                 'loftSetup':'default:loftList',
                 'special_swim':'none:wave:sine',
                 'ribbonAim': 'none:stable:stableBlend',
                 'ribbonConnectBy': 'constraint:matrix',
                 'ribbonExtendEnds':'bool',
                 'ikMidControlNum':'int',
                 'ikMidSetup':'none:ribbon:prntConstraint:linearTrack:cubicTrack',
                 'ikBaseDynParentMode':BLOCKSHARE._d_attrsTo_make['dynParentMode'],
                 'ikMidDynParentMode':BLOCKSHARE._d_attrsTo_make['dynParentMode'],
                 'ikMidDynScaleMode':BLOCKSHARE._d_attrsTo_make['dynParentScaleMode'],
                 'reverseSetup':'none:fkOnly',
                 'segmentType':'ribbon:ribbonLive:spline:curve:linear:parent:bezier',
                 'segmentStretchBy':'translate:scale',
                 'ikSplineBezierMode':BLOCKSHARE._d_attrsTo_make['ikSplineBezierMode'],
                 'ikBezierControlShape':BLOCKSHARE._d_attrsTo_make['ikBezierControlShape'],
                 'ikBase':'none:cube:simple:hips:head',
                 'settingsPlace':'start:end:cog',
                 'blockProfile':'string',#':'.join(d_block_profiles.keys()),
                 #'blockProfile':':'.join(d_block_profiles.keys()),
                 #'ikEnd':'none:cube:bank:foot:hand:tipBase:tipMid:tipEnd:proxy',
                 'ikEnd':'helper:tipBase:tipMid:tipEnd',
                 'ikSplineTwistEndConnect':'bool',
                 'ikSplineExtendEnd':'bool',                 
                 'ikSplineAimEnd':'bool',
                 'ikSplineParentSegEnd':'bool',
                 'ikSplineTwistAxis':'x:y:z',
                 'ikSplineTwistUpStart':BLOCKSHARE._d_attrsTo_make['shapeDirection'],
                 'ikSplineTwistUpEnd':BLOCKSHARE._d_attrsTo_make['shapeDirection'],
                 'ikEndShape':'cast:locator:cube',
                 'ikEndLever':'bool',
                 'ikBaseExtend':'bool',
                 'ikEndExtend':'bool',
                 'addPivot':'none:simple:wobbleAdd:wobbleOnly:ballRotate',
                 #'nameIter':'string',
                 #'numControls':'int',
                 #'numShapers':'int',
                 #'numJoints':'int'
                 }

d_defaultSettings = {'version':__version__,
                     'followParentBank':False,
                     'baseSize':MATH.get_space_value(__dimensions[1]),
                     'baseAim':[0,1,0],
                     'numControls': 3,
                     'numSubShapers':0,
                     'formAim':'simple',
                     'shapersAim':'chain',
                     'shapersAimUp':'handle',
                     'loftSetup':0,
                     'loftShape':'circle',
                     'numShapers':3,
                     'controlOffsetMult':1.0,                     
                     'castVector':'up',
                     'squashMeasure':'arcLength',
                     'squash':'simple',
                     'squashFactorMax':1.0,
                     'squashFactorMin':0.0,
                     'squashInflateFactorMax':1.0,
                     'squashInflateFactorMin':0.0,
                     'squashInflateFactorMode':'midPeak',
                     'ikSplineTwistEndConnect':True,
                     'loftList':['square','circle','square'],
                     'visLabels':True,
                     'ikMidSetup':'prntConstraint',
                     'squash':'both',
                     'squashExtraControl':True,
                     'squashInflateControl':True,
                     'ribbonAim':'stableBlend',
                     'ribbonParam':'blend',
                     'settingsPlace':1,
                     'ikSplineTwistAxis':'z',
                     'ikSplineTwistUpStart':'y+',
                     'ikSplineTwistUpEnd':'y+',
                     'loftSides': 10,
                     'loftSplit':1,
                     'loftDegree':'linear',
                     'numSpacePivots':2,
                     'proxyGeoRoot':1,
                     'meshBuild':True,
                     'ikBase':'cube',
                     'ikEnd':'helper',
                     'buildEnd':'joint',
                     'ikOrientToWorld':True,
                     'ikSetup':'ribbon',
                     'numJoints':5,
                     'proxyDirect':True,
                     'spaceSwitch_direct':False,
                     'spaceSwitch_fk':False,
                     'nameList':['',''],
                     'jointRadius':.1,
                     'visJointHandle':1,
                     'shapeDirection':'y+',
                     'ribbonExtendEnds':True,
                     'ribbonAttachEndsToInfluence':'both',
                     'special_swim':'none',
                     'segmentType':'ribbon',
                     'ikDynParentMode':'space',
                     'ikBaseDynParentMode':'space',
                     'ikSplineParentSegEnd':False,
                     #'blockProfile':'spine',
                     'scaleSetup':False,
                     'squashSkipAim':True,
                     'segmentStretchBy':'scale',
                     'ikSplineBezierMode':'uniform',
                     'ikBezierControlShape':'ball',
                     'attachPoint':'closest',}



#Skeletal stuff ------------------------------------------------------------------------------------------------
d_skeletonSetup = {'mode':'curveCast',
                   'targetsMode':'prerigHandles',
                   'helperUp':'z-',
                   'countAttr':'neckJoints',
                   'targets':'jointHelper'}

#d_preferredAngles = {'head':[0,-10, 10]}#In terms of aim up out for orientation relative values, stored left, if right, it will invert
#d_rotationOrders = {'head':'yxz'}
d_controlDat_links = {
    'fk' : ['leverFK','controlsFK','controlFK','fkReverseControls'],
    'ik' : ['leverFK', 'controlsIK',
            'controlIKBase',
            'controlIKMid','controlSegMidIK',
            'controlIKEnd','controlIK',
            'controlBallRotation','leverIK',
            'controlIKBallHinge','controlIKBall','controlIKToe',
            'controlIKMid','leverIK','eyeLookAt','lookAt',
            'ikBase'],
    'root' : ['cog','rigRoot','scaleRoot'],
}

#=================================================================================================
#>> Define
#================================================================================================
#@cgmGEN.Timer
def define(self):
    #try:
    _str_func = 'define'
    log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
    log.debug(self)
    
    _short = self.mNode
    
    for a in 'baseAim','baseSize','baseUp':
        ATTR.set_hidden(_short,a,True)
        
    ATTR.set_min(_short, 'numControls', 1)
    ATTR.set_min(_short, 'loftSides', 3)
    ATTR.set_min(_short, 'loftSplit', 1)
    ATTR.set_min(_short, 'numShapers', 2)
    self.doConnectOut('sy',['sx','sz'])    
    ATTR.set_alias(_short,'sy','blockScale')
    self.setAttrFlags(['sx','sz'])
    
    _blockScale = self.blockScale
    
    #Clean and data query ================================================================
    _shapes = self.getShapes()
    if _shapes:
        log.debug("|{0}| >>  Removing old shapes...".format(_str_func))        
        mc.delete(_shapes)
        defineNull = self.getMessage('defineNull')
        if defineNull:
            log.debug("|{0}| >>  Removing old defineNull...".format(_str_func))
            mc.delete(defineNull)
        self.verify()
    
    
    _size = self.atUtils('defineSize_get')
    """
    _crv = CURVES.create_fromName(name='locatorForm',
                                  direction = 'z+', size = _size)

    SNAP.go(_crv,self.mNode,)
    CORERIG.override_color(_crv, 'white')
    CORERIG.shapeParent_in_place(self.mNode,_crv,False)
    self.addAttr('cgmColorLock',True,lock=True,hidden=True)"""
    
    mDefineNull = self.atUtils('stateNull_verify','define')
    mHandleFactory = self.asHandleFactory()
    
    #Joint Label ---------------------------------------------------------------------------
    #mHandleFactory.addJointLabel(self,self.blockProfile)
    
    self.atUtils('shapeDirection_toBaseDat')
    
    
    #Define our controls ===================================================================
    _d = {'start':{'color':'white'},
          'end':{'color':'white','defaults':{'ty':1}},
          'rp':{'color':'redBright','jointLabel':False,'defaults':{'tx':.5}},              
          'up':{'color':'greenBright','jointLabel':False,'defaults':{'tz':-1}}}
    
    for k,d in list(_d.items()):
        d['arrow'] = 1
        d['tagOnly'] = 1
        
        
    md_handles = {}
    ml_handles = []
    md_vector = {}
    md_jointLabels = {}

    _l_order = ['end','up','rp','start']

    _resDefine = self.UTILS.create_defineHandles(self, _l_order, _d, _size,
                                                 rotVecControl=True,
                                                 blockUpVector = self.baseDat['up'],
                                                 startScale=True)
    md_vector = _resDefine['md_vector']
    md_handles = _resDefine['md_handles']        
    self.UTILS.define_set_baseSize(self)
    
    #if self.hasAttr('jointRadius'):
    """
    _crv = CURVES.create_fromName(name='sphere',#'arrowsAxis', 
                                  bakeScale = 1,                                              
                                  direction = 'z+', size = 1.0)

    mJointRadius = cgmMeta.validateObjArg(_crv,'cgmControl',setClass = True)
    mJointRadius.p_parent = mDefineNull
    mJointRadius.doSnapTo(self.mNode)
    CORERIG.override_color(mJointRadius.mNode, 'black')
    
    mJointRadius.rename("jointRadiusVis")
    _base = self.atUtils('get_shapeOffset')*4
    if self.jointRadius < _base:
        self.jointRadius = _base
    self.doConnectOut('jointRadius',"{0}.scale".format(mJointRadius.mNode),pushToChildren=1)    
    mJointRadius.dagLock()
    mJointRadius.connectParentNode(self, 'rigBlock','jointRadiusVisualize') """
        
        
    #Rotate Plane ======================================================================
    self.UTILS.create_define_rotatePlane(self, md_handles,md_vector)
    _end = md_handles['end'].mNode
    #self.doConnectIn('baseSizeX',"{0}.width".format(_end))
    #self.doConnectIn('baseSizeY',"{0}.height".format(_end))
    #self.doConnectIn('baseSizeZ',"{0}.length".format(_end))
    
    self.UTILS.rootShape_update(self)        
    _dat = self.baseDat
    _dat['baseSize'] = self.baseSize
    self.baseDat = _dat
    BLOCKSHAPES.addJointRadiusVisualizer(self, mDefineNull)
    ml_order = [md_handles['end'],
                md_handles['start'],
                md_handles['up'],
                md_handles['rp'],
                self]
    self.UTILS.controller_walkChain(self,ml_order,'define')
    
    return
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
    
    
    
#================================================================================================
#>> Form
#===============================================================================================
def formDelete(self):
    try:
        _str_func = 'formDelete'
        log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        for k in ['end','rp','up','lever','aim','start']:
            mHandle = self.getMessageAsMeta("define{0}Helper".format(k.capitalize()))
            if mHandle:
                l_const = mHandle.getConstraintsTo(typeFilter=['point','orient','parent'])
                if l_const:
                    log.debug("currentConstraints...")
                    pos = mHandle.p_position
        
                    for i,c in enumerate(l_const):
                        log.debug("{0} : {1}".format(i,c))
                        if not mc.ls(c,type='aimConstraint'):
                            mc.delete(c)
                    mHandle.p_position = pos
                if k == 'end':
                    _end = mHandle.mNode                    
                    _baseSize = []
                    for a in 'width','height','length':
                        _baseSize.append(ATTR.get(_end,a))
                    self.baseSize = _baseSize
                    _dat = self.baseDat
                    _dat['baseSize'] = self.baseSize
                    self.baseDat = _dat
                    #self.doConnectIn('baseSizeX',"{0}.width".format(_end))
                    #self.doConnectIn('baseSizeY',"{0}.height".format(_end))
                    #self.doConnectIn('baseSizeZ',"{0}.length".format(_end))                    
        
                mHandle.v = True
                mHandle.template = False        
        self.defineLoftMesh.v = True

    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
def form(self):
    try:
        _str_func = 'form'
        log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        
        #LenSub shapers -------------------------------------------------------------------
        _cnt = self.numShapers-1
        _dat = self.datList_get('numSubShapers')
        _diff = _cnt - len(_dat)
        if len(_dat) < _cnt:
            #l_subs = [self.numSubShapers for i in xrange(self.numShapers-1)]
            for i in range(0,_diff):
                self.datList_append('numSubShapers', self.numSubShapers)
        
        
        #Initial checks =====================================================================================
        log.debug("|{0}| >> Initial checks...".format(_str_func)+ '-'*40)
        _short = self.p_nameShort
        _side = self.UTILS.get_side(self)
            
        _l_basePosRaw = self.datList_get('basePos') or [(0,0,0)]
        _l_basePos = [self.p_position]
        
        _ikSetup = self.getEnumValueString('ikSetup')
        _ikEnd = self.getEnumValueString('ikEnd')
        _loftSetup = self.getEnumValueString('loftSetup')
        _shapersAim = self.getEnumValueString('shapersAim')
        _shapersAimUp = self.getEnumValueString('shapersAimUp') or 'blockOrient'    

        #Get base dat =======================================================================            
        log.debug("|{0}| Base dat...".format(_str_func)+ '-'*40)
        md_defineHandles,md_vectorHandles = self.UTILS.define_getHandles(self)
        
        mDefineLoftMesh = self.defineLoftMesh
        mRootUpHelper = self.vectorUpHelper    
        _mVectorAim = MATH.get_obj_vector(self.vectorEndHelper.mNode,asEuclid=True)
        _mVectorUp = MATH.get_obj_vector(mRootUpHelper.mNode,'y+',asEuclid=True)    
        mDefineEndObj = self.defineEndHelper
        mDefineUpObj = self.defineUpHelper
        mDefineStartObj = self.defineStartHelper
        
        self.atUtils('jointRadius_guess',mDefineStartObj.mNode)#...size our jointRadius
    
        _v_range = DIST.get_distance_between_points(self.p_position,
                                                    mDefineEndObj.p_position)
        log.debug("|{0}| >> Generating more pos dat | bbHelper: {1} | range: {2}".format(_str_func,
                                                                                         mDefineLoftMesh.p_nameShort,
                                                                                         _v_range))
        _size_width = mDefineEndObj.width#...x width
        _size_height = mDefineEndObj.height#

        _end = DIST.get_pos_by_vec_dist(_l_basePos[0], _mVectorAim, _v_range)
        _size_length = mDefineEndObj.length#DIST.get_distance_between_points(self.p_position, _end)
        _size_handle = _size_width * 1.25
        self.baseSize = [_size_width,_size_height,_size_length]
            
        _size_handle = _size_width * 1.25
        _size_loft = MATH.smartMax(_size_width,_size_height)
    
        _l_basePos.append(_end)
        log.debug("|{0}| >> baseSize: {1}".format(_str_func, self.baseSize))
    
        
        #Hide define stuff ---------------------------------------------
        log.debug("|{0}| >> hide define stuff...".format(_str_func)+ '-'*40)
        mDefineLoftMesh.v = False
        mDefineUpObj.v = False
        mDefineEndObj.v = False
        mDefineStartObj.v= False
        #Create temple Null ==================================================================================
        log.debug("|{0}| >> nulls...".format(_str_func)+ '-'*40)
        mFormNull = self.UTILS.stateNull_verify(self,'form')
        mNoTransformNull = self.atUtils('noTransformNull_verify','form')
        mHandleFactory = self.asHandleFactory()
        
        int_shapers = self.numShapers
        _loftSetup = self.getEnumValueString('loftSetup')
        if _loftSetup == 'loftList':
            self.UTILS.verify_loftList(self,int_shapers)
                    
        #>>> Connections ====================================================================================
        log.debug("|{0}| >> Shapers ...".format(_str_func)+ '-'*60)
    
        log.debug("vectorAim: {0}".format(_mVectorAim))
    
        pos_self = self.p_position
        pos_aim = DIST.get_pos_by_vec_dist(pos_self, _mVectorAim, 5)        
        mNoTransformNull = BLOCKUTILS.noTransformNull_verify(self,'form')
    
        _shaperAim = self.getEnumValueString('shaperAim')
        
        #Get base dat =============================================================================        
        _b_lever = False
        md_handles = {}
        ml_handles = []
        md_loftHandles = {}
        ml_loftHandles = []
    
        _loftShapeBase = self.getEnumValueString('loftShape')
        _loftShape = 'loft' + _loftShapeBase[0].capitalize() + ''.join(_loftShapeBase[1:])
        _loftSetup = self.getEnumValueString('loftSetup')
    
        #cgmGEN.func_snapShot(vars())
    
        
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
    
        #>>> Connections ================================================================================
        self.msgList_connect('formHandles',[mObj.mNode for mObj in ml_handles_chain])
    
        #>>Loft Mesh ==================================================================================
        if self.numShapers:
            targets = [mObj.loftCurve.mNode for mObj in ml_shapers]
            self.msgList_connect('shaperHandles',[mObj.mNode for mObj in ml_shapers])
        else:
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
    
        mNoTransformNull.v = False
    
        """
        SNAP.aim_atPoint(md_handles['end'].mNode, position=_l_basePos[0], aimAxis="z-", mode='vector', vectorUp=_mVectorUp)
    
        SNAP.aim_atPoint(md_handles['start'].mNode, position=_l_basePos[-1], aimAxis="z+", mode='vector', vectorUp=_mVectorUp)
        """
        #Constrain the define end to the end of the form handles
        #mc.pointConstraint(md_handles['start'].mNode,mDefineEndObj.mNode,maintainOffset=False)
        
        #mc.scaleConstraint([md_handles['end'].mNode,md_handles['start'].mNode],mDefineEndObj.mNode,maintainOffset=True)            
            
            
        #End setup======================================================================================
        if _ikSetup != 'none':
            mEndHandle = ml_handles_chain[-1]
            log.debug("|{0}| >> ikSetup. End: {1}".format(_str_func,mEndHandle))
            mHandleFactory.setHandle(mEndHandle.mNode)
            _bankSize = [_size_width,
                         _size_width,
                         _size_width]
            
            if _ikEnd == 'bank':
                log.debug("|{0}| >> Bank setup".format(_str_func)) 
                mHandleFactory.addPivotSetupHelper(baseSize = _bankSize).p_parent = mFormNull
            elif _ikEnd in ['foot','paw']:
                log.debug("|{0}| >> foot setup".format(_str_func)) 
                mFoot,mFootLoftTop = mHandleFactory.addFootHelper(baseSize=_bankSize)
                mFoot.p_parent = mFormNull
            elif _ikEnd == 'proxy':
                log.debug("|{0}| >> proxy setup".format(_str_func)) 
                mProxy = mHandleFactory.addProxyHelper(shapeDirection = 'z+',baseSize=_bankSize)
                mProxy.p_parent = mEndHandle
                
                pos_proxy = SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
                                                     'axisBox','z+',False)
                
                log.debug("|{0}| >> posProxy: {1}".format(_str_func,pos_proxy))
                mProxy.p_position = pos_proxy
                CORERIG.copy_pivot(mProxy.mNode,mEndHandle.mNode)
                
        #Aim end handle -----------------------------------------------------------------------------------
        SNAP.aim_atPoint(md_handles['end'].mNode, position=_l_basePos[0], 
                         aimAxis="z-", mode='vector', vectorUp=_mVectorUp)
        
        
        self.UTILS.form_shapeHandlesToDefineMesh(self)
        
        ml_targets = cgmMeta.asMeta(targets,'cgmObject')
        self.UTILS.controller_walkChain(self,ml_targets,'form')
        
        self.blockState = 'form'#...buffer
    
                
    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

#=============================================================================================================
#>> Prerig
#=============================================================================================================
def prerig(self):
    _str_func = 'prerig'
    _short = self.p_nameShort
    _side = self.atUtils('get_side')
    log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
    log.debug(self)
    
    self.atUtils('module_verify')
    
    log.debug("|{0}| >> [{1}] | side: {2}".format(_str_func,_short, _side))   
    
    #Create some nulls Null  =========================================================================
    mPrerigNull = self.atUtils('prerigNull_verify')
    mNoTransformNull = self.UTILS.noTransformNull_verify(self,'prerig')
    

    #> Get our stored dat=============================================================================
    mHandleFactory = self.asHandleFactory()
    
    ml_formHandles = self.msgList_get('formHandles')
    
    mStartHandle = ml_formHandles[0]    
    mEndHandle = ml_formHandles[-1]    
    mOrientHelper = mStartHandle.orientHelper
    
    
    ml_handles = []
    ml_jointHandles = []
    
    _size = MATH.average(mHandleFactory.get_axisBox_size(mStartHandle.mNode))
    #DIST.get_bb_size(mStartHandle.loftCurve.mNode,True)[0]
    _sizeSub = self.atUtils('get_shapeOffset')*2#_size * .33
    _vec_root_up = ml_formHandles[0].orientHelper.getAxisVector('y+')
    
    idx_IK = -1
    
    #Initial logic=========================================================================================
    log.debug("|{0}| >> Initial Logic...".format(_str_func)) 
    
    _pos_start = mStartHandle.p_position
    _pos_end = mEndHandle.p_position 
    _vec = MATH.get_vector_of_two_points(_pos_start, _pos_end)
    _offsetDist = DIST.get_distance_between_points(_pos_start,_pos_end) / (self.numControls - 1)
    
    _mVectorAim = MATH.get_vector_of_two_points(_pos_start, _pos_end,asEuclid=True)
    _mVectorUp = mOrientHelper.getAxisVector('y+',asEuclid=True)#_mVectorAim.up()
    _worldUpVector = [_mVectorUp.x,_mVectorUp.y,_mVectorUp.z]        

    
    #Track curve ============================================================================
    log.debug("|{0}| >> TrackCrv...".format(_str_func)+'-'*40) 
    
    _trackCurve = mc.curve(d=1,p=[mObj.p_position for mObj in ml_formHandles])
    mTrackCurve = cgmMeta.validateObjArg(_trackCurve,'cgmObject')
    mTrackCurve.rename(self.cgmName + 'prerigTrack_crv')
    mTrackCurve.parent = mNoTransformNull
    
            
    l_clusters = []
    #_l_clusterParents = [mStartHandle,mEndHandle]
    for i,cv in enumerate(mTrackCurve.getComponents('cv')):
        _res = mc.cluster(cv, n = 'test_{0}_{1}_pre_cluster'.format(ml_formHandles[i].p_nameBase,i))
        #_res = mc.cluster(cv)
        mCluster = cgmMeta.asMeta(_res[1])
        mCluster.v = 0
        mCluster.p_parent =  ml_formHandles[i].getMessage('loftCurve')[0]
        l_clusters.append(_res)
            
    mc.rebuildCurve(mTrackCurve.mNode, d=3, keepControlPoints=False,ch=1,n="reparamRebuild")
    
    """
    mTrackCurve.parent = mNoTransformNull
    #mLinearCurve.inheritsTransform = False
    ml_trackSkinJoints = []
    for mObj in ml_formHandles:
        mJnt = mObj.loftCurve.doCreateAt('joint')
        mJnt.parent = mObj.loftCurve
        ml_trackSkinJoints.append(mJnt)
        
    mTrackCluster = cgmMeta.validateObjArg(mc.skinCluster ([mJnt.mNode for mJnt in ml_trackSkinJoints],
                                                           mTrackCurve.mNode,
                                                           tsb=True,
                                                           maximumInfluences = 1,
                                                           normalizeWeights = 1,dropoffRate=2.5),
                                          'cgmNode',
                                          setClass=True)
    
    mTrackCluster.doStore('cgmName', mTrackCurve)
    mTrackCluster.doName()    
        
        """
    """
    l_scales = []
    for mHandle in ml_formHandles:
        l_scales.append(mHandle.scale)
        mHandle.scale = 1,1,1"""
        
    _l_pos = CURVES.returnSplitCurveList(mTrackCurve.mNode,self.numControls,markPoints = False)
    
    #_l_pos = [ DIST.get_pos_by_vec_dist(_pos_start, _vec, (_offsetDist * i)) for i in range(self.numControls-1)] + [_pos_end]
        
    #_sizeUse = self.atUtils('get_shapeOffset')
    mDefineEndObj = self.defineEndHelper    
    #_size_width = mDefineEndObj.width#...x width        
    #_sizeUse1 = _size_width/ 3.0 #self.atUtils('get_shapeOffset')
    #_sizeUse2 = self.atUtils('get_shapeOffset') * 2
    #_sizeUse = min([_sizeUse1,_sizeUse2])
    
    
    _sizeUse = self.jointRadius
    
    
    #Sub handles... ------------------------------------------------------------------------------------
    log.debug("|{0}| >> PreRig Handle creation...".format(_str_func))
    ml_aimGroups = []
    for i,p in enumerate(_l_pos):
        log.debug("|{0}| >> handle cnt: {1} | p: {2}".format(_str_func,i,p))
        
        """
        crv = CURVES.create_fromName('axis3d', size = _sizeUse * 2.0)
        mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
        mHandle.addAttr('cgmColorLock',True,lock=True,hidden=True)
    
        ml_shapes = mHandle.getShapes(asMeta=1)
        crv2 = CURVES.create_fromName('sphere', size = _sizeUse * 2.5)
        CORERIG.override_color(crv2, 'black')
        SNAP.go(crv2,mHandle.mNode)
        CORERIG.shapeParent_in_place(mHandle.mNode,crv2,False)"""
            
        crv = CURVES.create_fromName('cubeOpen', size = _sizeUse)
        mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
        #mHandle = cgmMeta.cgmObject(crv, name = 'handle_{0}'.format(i))
        _short = mHandle.mNode
        ml_handles.append(mHandle)
        mHandle.p_position = p
        
        if p == _l_pos[-1]:
            SNAP.aim_atPoint(mHandle.mNode,_l_pos[i-1], aimAxis='z-',mode = 'vector',vectorUp=_worldUpVector)
        else:
            SNAP.aim_atPoint(mHandle.mNode,_l_pos[i+1], mode = 'vector',vectorUp=_worldUpVector)
        
        
        """
        if p == _l_pos[-1]:
            SNAP.aim_atPoint(_short,_l_pos[-2],'z-', 'y+', mode='vector', vectorUp = _vec_root_up)
        else:
            SNAP.aim_atPoint(_short,_l_pos[i+1],'z+', 'y+', mode='vector', vectorUp = _vec_root_up)
        """
        mHandle.p_parent = mPrerigNull
        
        mGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'master')
        ml_aimGroups.append(mGroup)
        _vList = DIST.get_normalizedWeightsByDistance(mGroup.mNode,[mStartHandle.mNode,mEndHandle.mNode])

        _res_attach = RIGCONSTRAINT.attach_toShape(mGroup.mNode, mTrackCurve.mNode, 'conPoint')
        TRANS.parent_set(_res_attach[0], mNoTransformNull.mNode)

        mHandleFactory = self.asHandleFactory(mHandle.mNode)
        
        #Convert to loft curve setup ----------------------------------------------------
        #ml_jointHandles.append(mHandleFactory.addJointHelper(baseSize = _sizeUse))

        mHandleFactory.color(mHandle.mNode,controlType='sub')
    
    
    #ml_handles.append(mEndHandle)
    
    ml_handles[0].connectChildNode(mOrientHelper.mNode,'orientHelper')      
    
    #mc.delete(_res_body)
    self.msgList_connect('prerigHandles', ml_handles)                
    self.atUtils('prerigHandles_getNameDat',True)
    for mHandle in ml_handles:
        BLOCKSHAPES.addJointLabel(self,mHandle,mHandle.cgmName)
        
        
    #Driven curve ============================================================================
    log.debug("|{0}| >> TrackCrv...".format(_str_func)+'-'*40) 
    _trackCurve,l_clusters = CORERIG.create_at([mObj.mNode for mObj in ml_handles], 'cubicTrack',
                                               baseName = self.p_nameBase)
    mDrivenCurve = cgmMeta.asMeta(_trackCurve)
    mDrivenCurve.rename(self.cgmName + 'prerigDriven_crv')
    mDrivenCurve.parent = mNoTransformNull

    mc.rebuildCurve(mDrivenCurve.mNode, d=2, keepControlPoints=0,ch=1,n="reparamRebuild")
    mPrerigNull.connectChildNode(mDrivenCurve.mNode,'drivenCurve')
    

    #...pivot -----------------------------------------------------------------------------
    if self.addPivot and self.addPivot != 'none':
        _size_pivot = _size
        _pivotSetup = self.getEnumValueString('addPivot')
        if _pivotSetup in ['simple','wobbleOnly','wobbleAdd','ballRotate']:
            if ml_formHandles:
                _size_pivot = DIST.get_bb_size(ml_formHandles[0].mNode,True,True)
                    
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

            if _pivotSetup in ['wobbleOnly','wobbleAdd','ballRotate']:
                #...Make Pivot point
                #...Make Tilt shape
                
                #Tilt Shape ------------------------------------------------------------------------------
                crv = CURVES.create_fromName('arrowsOnBall', direction = 'y+', size = _size_pivot * 2.0)
                mTilt = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
                
                BLOCKSHAPES.color(self, mTilt,controlType='sub')
                
                # mTilt.scale = 2,2,2
                
                mTilt.p_position = ml_formHandles[-1].p_position
                mTilt.p_parent = mPivot
                
                mTilt.addAttr('cgmName','tilt')
                mTilt.addAttr('cgmType','pivotHelper')            
                mTilt.doName()
                
                mPivot.connectChildNode(mTilt,'pivotTilt')
                self.msgList_append('prerigHandles',mTilt)
                
                #...Make Spin shape ------------------------------------------------------------------------------
                mSpin = mHandleFactory.buildBaseShape('arrowRotate180_smallest')
                BLOCKSHAPES.color(self, mSpin,controlType='sub')
                
                mSpin.p_parent = mPivot
                mSpin.resetAttrs()
                mSpin.p_position = ml_formHandles[0].p_position

                mSpin.rx = 90
                mSpin.rz = 90
                # mSpin.scale = _size_pivot,_size_pivot,_size_pivot
                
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

    #Settings =======================================================================================
    mSettings = BLOCKSHAPES.settings(self,mPrerigNull = mPrerigNull)
    self.msgList_connect('prerigHandles', ml_handles)
    
    #Point Contrain the rpHandle -------------------------------------------------------------------------
    mVectorRP = self.getMessageAsMeta('vectorRpHelper')
    str_vectorRP = mVectorRP.mNode
    ATTR.set_lock(str_vectorRP,'translate',False)
    
    mc.pointConstraint([ml_handles[0].mNode], str_vectorRP,maintainOffset=False)
    ATTR.set_lock(str_vectorRP,'translate',True)
    
    #Move start and end... ------------------------------------------------------------------------
    #ml_handles[0].p_position = CURVES.getPercentPointOnCurve(mTrackCurve.mNode, .05)
    #ml_handles[-1].p_position = CURVES.getPercentPointOnCurve(mTrackCurve.mNode, .95)
    
    self.atUtils('prerig_handlesLayout','even','cubic',2)
    

    self.UTILS.controller_walkChain(self,ml_handles,'prerig')
    
    #IK handles....------------------------------------------------------------------------------
    d_ikHandles = {'start':{'idx':0},
                   'end':{'idx':-1}}
    l_ikHandlesKeys = ['start','end']
    
    str_start = self.getEnumValueString('ikBase')
    if str_start in ['hips','head']:
        d_ikHandles['start']['idx'] = 1
        
    str_end = self.getEnumValueString('ikEnd')
    if str_end == 'tipBase':
        d_ikHandles['end']['idx'] = -2
        
    #num of mid handles...
    _ikMidControlNum = self.ikMidControlNum
    if self.ikMidControlNum:
        if _ikMidControlNum == 1:
            _values = [.5]
        elif _ikMidControlNum == 2:
            _values = [.33,.66]
        else:
            _values = MATH.get_splitValueList(0,1,_ikMidControlNum + 2,True, .2, .8)  
        
        for i,v in enumerate(_values):
            _key = 'mid_{}'.format(i)
            l_ikHandlesKeys.insert(-1,_key)
            d_ikHandles[_key] = {'pos': CURVES.getPercentPointOnCurve(mTrackCurve.mNode, v) }
            
    #cgmGEN.func_snapShot(vars())
    ml_ikHandles = []
    ml_midIKHandles = []
    for key in l_ikHandlesKeys:
        dat = d_ikHandles[key]
        
        if key.startswith('mid'):
            _str = 'ik{0}_Handle'.format(CORESTRING.capFirst(key))                        
            crv = CURVES.create_fromName('locatorForm', size = _sizeUse * 3.0)
            BLOCKSHAPES.color(self,crv,controlType='sub')
        else:
            _str = 'ik{0}Handle'.format(CORESTRING.capFirst(key))            
            crv = CURVES.create_fromName('axis3d', size = _sizeUse * 2.0)
            
        mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
        mHandle.addAttr('cgmColorLock',True,lock=True,hidden=True)
        self.connectChildNode(mHandle.mNode,_str)
        
        mHandle.rename("{0}_{1}".format(self.cgmName,_str))
        
        if key.startswith('mid'):
            mHandle.doSnapTo(ml_handles[d_ikHandles['start']['idx']])
            mHandle.p_position = dat['pos']
            if BEZIERIKBLOCK.block_bezier_prerig_curve_active(self):
                # Prerig bezier anchor: orient like the start ik / prerig handles — aim at the next
                # point down the chain with the chain up — not the start handle's orient.
                _idx_key = l_ikHandlesKeys.index(key)
                _next_key = l_ikHandlesKeys[_idx_key + 1] if _idx_key + 1 < len(l_ikHandlesKeys) else None
                if _next_key and _next_key.startswith('mid'):
                    _pos_next = d_ikHandles[_next_key]['pos']
                else:
                    _pos_next = ml_handles[-1].p_position
                SNAP.aim_atPoint(mHandle.mNode, _pos_next, mode='vector', vectorUp=_worldUpVector)
            mHandle.p_parent = mPrerigNull
            ml_midIKHandles.append(mHandle)
    
            #res_attach = RIGCONSTRAINT.attach_toShape(mTrackGroup.mNode,mTrackCurve.mNode,'conPoint')
            #TRANS.parent_set(res_attach[0],mNoTransformNull.mNode)            
            
            
        else:
            mHandle.doSnapTo(ml_handles[dat.get('idx',0)])
            mHandle.p_parent = mPrerigNull# ml_handles[dat.get('idx',0)]
            
        mTrackGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
        
        #Need to resolve this better
        #self.msgList_append('prerigHandles', mHandle)
        if key == 'start':
            ml_ikHandles.insert(0,mHandle)
        elif key == 'end':
            ml_ikHandles.append(mHandle)
        else:
            ml_ikHandles.insert(1,mHandle)
        
        
    if ml_midIKHandles:
        mPrerigNull.msgList_connect('ikMidHelpers', ml_midIKHandles)
        
    mPrerigNull.msgList_connect('ikHelpers', ml_ikHandles)
    self.UTILS.controller_walkChain(self,ml_ikHandles,'prerig')

    #Prerig bezier — ikSetup=bezier + ikSplineBezierMode=prerig only ================================
    if BEZIERIKBLOCK.block_bezier_prerig_curve_active(self):
        if str_start in ['hips','head'] or str_end == 'tipBase':
            # Rig bezier spans every ik joint (first..last), so the curve runs handle 0..-1 here too.
            log.warning(cgmGEN.logString_msg(
                _str_func, 'ikBase {0} / ikEnd {1} | prerig bezier spans first..last prerig handle, '
                'not the ik start/end handles — verify base/end mains'.format(str_start, str_end)))
        # Form-only track curve — ikMid anchors follow this (create_jointHelpers) so nothing that
        # rides the bezier feeds back into its anchors.
        mPrerigNull.connectChildNode(mTrackCurve.mNode, 'bezierPrerigTrackCurve')
        # Anchors match the rig bezier mains: first prerig handle, ikMids, last prerig handle.
        ml_bezierAnchors = [ml_handles[0]] + list(ml_midIKHandles) + [ml_handles[-1]]
        mBezierPrerig = BEZIERIKBLOCK.prerig_bezier_curve_build(self, ml_bezierAnchors, _sizeUse)
        # Interior prerig handles ride the bezier (arc length) like the joint helpers.
        BEZIERIKBLOCK.prerig_bezier_handles_ride(ml_handles, mBezierPrerig, mNoTransformNull)

    
    #...cog -----------------------------------------------------------------------------
    mCog = False
    
    if self.addCog:
        mCog = self.asHandleFactory(ml_formHandles[0]).addCogHelper(baseSize = self.jointRadius * 5, shapeDirection= self.getEnumValueString('shapeDirection'))
        
        mShape = mCog.shapeHelper
        mShape.p_parent = mPrerigNull
        mCog.p_parent = mPrerigNull
        
        for mObj in mCog,mShape:
            mObj.p_position = ml_handles[d_ikHandles['start']['idx']].p_position
        
        self.UTILS.controller_walkChain(self,[mCog,mShape],'prerig')
        
    create_jointHelpers(self,force=True)


    #Close out =======================================================================================
    mNoTransformNull.v = False
    #cgmGEN.func_snapShot(vars())
    
    #if self.getMessage('formLoftMesh'):
        #mFormLoft = self.getMessage('formLoftMesh',asMeta=True)[0]
        #mFormLoft.v = False        
        
    return True


def attachToCurve(mHandle,mCrv,mShape = None,parentTo=None,pct = None, blend = True):
    if not mHandle.getMessage('trackGroup'):
        mHandle.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
        
    mTrackGroup = mHandle.trackGroup
    for mConst in mTrackGroup.getConstraintsTo(asMeta=1):
        mConst.delete()

    if not pct:
        
        param = CURVES.getUParamOnCurve(mHandle.mNode, mCrv.mNode)
        
        if not mShape:
            mShape = mCrv.getShapes(asMeta=1)[0]
        _minU = mShape.minValue
        _maxU = mShape.maxValue
        pct = MATH.get_normalized_parameter(_minU,_maxU,param)        

    if not mShape:
        mShape = mCrv.getShapes(asMeta=1)[0]

    _poci = CURVES.create_pointOnInfoNode(mShape.mNode, turnOnPercentage=1)
    if not _poci:
        raise ValueError(
            'attachToCurve failed to create pointOnCurveInfo for {0} on {1}'.format(
                mCrv.p_nameShort, mHandle.p_nameShort))
    mPointOnCurve = cgmMeta.asMeta(_poci)
    
    
    if blend:
        mPlug = cgmMeta.cgmAttr(mHandle.mNode, 'param', attrType = 'float',
                                minValue = 0.0, maxValue = 1.0,#len(ml_jointHelpers)-1, 
                                #defaultValue = .5, initialValue = .5,
                                keyable = True, hidden = False)
        mPlug.value = pct
        mPlug.p_defaultValue = pct
                
        mPointOnCurve.doConnectIn('parameter',mPlug.p_combinedName)
    else:
        mPointOnCurve.parameter = pct
        
    mTrackLoc = mHandle.doLoc()
    mPointOnCurve.doConnectOut('position',"{0}.translate".format(mTrackLoc.mNode))

    mTrackLoc.p_parent = parentTo
    mTrackLoc.v=False
    mc.pointConstraint(mTrackLoc.mNode,mHandle.trackGroup.mNode,maintainOffset = False)           

def create_jointHelpers(self,cnt=None, force = False):
    #>>Joint placers ================================================================================    
    _str_func = 'create_jointHelpers'
    mPrerigNull = self.prerigNull
    
    #Joint placer aim....
    
    #Clean up
    ml_jointHelpers = self.msgList_get('jointHelpers')
    if not force:
        if cnt and len(ml_jointHelpers) == cnt:
            return True
        if not cnt:
            if self.numJoints == len(ml_jointHelpers):
                return True
    
    #If we have existing, we want to save that result so we can try to match those changes 
    _targetCurve = None
    if ml_jointHelpers:
        _targetCurve = CORERIG.create_at(None, 'curveLinear',l_pos = [mObj.p_position for mObj in ml_jointHelpers])
    
    for mJointHelper in ml_jointHelpers:
        bfr = mJointHelper.getMessage('mController')
        if bfr:
            log.warning("Deleting controller: {0}".format(bfr))
            mc.delete(bfr)
        mJointHelper.delete()
            
    for k in ['jointHelpersGroup','jointHelpersNoTransGroup']:
        old = mPrerigNull.getMessage(k)
        if old:
            log.warning("Deleting old: {0}".format(old))
            mc.delete(old)
    
    old_loft = self.getMessage('jointLoftMesh')
    if old_loft:
        mc.delete(old_loft)
        
    if cnt:
        self.numJoints = cnt
    
    #data
    ml_handles = self.msgList_get('prerigHandles')
    mDriven = self.prerigNull.getMessageAsMeta('drivenCurve')
    # ikSetup=bezier + ikSplineBezierMode=prerig: joint helpers ride the prerig bezier (arc length) so
    # the skeleton sits on the same curve the IK solves on (drivenCurve leaves the bezier between
    # handles, which made the Head chain jump when IK turned on).
    mBezierPrerig = None
    if BEZIERIKBLOCK.block_bezier_prerig_curve_active(self):
        mBezierPrerig = BEZIERIKBLOCK.block_bezier_prerig_curve(self)
        if mBezierPrerig:
            mDriven = mBezierPrerig
        else:
            log.warning(cgmGEN.logString_msg(
                _str_func, 'prerig bezier mode but no bezierPrerigCurve — using drivenCurve'))
    mNoTrans = self.noTransPrerigNull
    
    ml_formHandles = self.msgList_get('formHandles')
    mStartHandle = ml_formHandles[0]    
    mEndHandle = ml_formHandles[-1]    
    mOrientHelper = mStartHandle.orientHelper
    
    
    l_pcts = [i*(1.0/(self.numJoints-1)) for i in range(self.numJoints-1)] + [1.0]
    
    #pprint.pprint(l_pcts)
    _size = self.jointRadius
    
    mGroupNoTrans = mNoTrans.doCreateAt('null')
    mGroupNoTrans.rename('jointHelpers_noTransGroup')
    mPrerigNull.connectChildNode(mGroupNoTrans.mNode,'jointHelpersNoTransGroup')
    mGroupNoTrans.p_parent = mNoTrans
    
    mGroup = mPrerigNull.doCreateAt('null')
    mGroup.rename('jointHelpersGroup')
    _size = self.jointRadius
    mPrerigNull.connectChildNode(mGroup.mNode,'jointHelpersGroup')
    mGroup.p_parent = mPrerigNull    
    
    
    _l_names = self.atUtils('skeleton_getNameDicts',False,cgmType = 'jointHelper')
    
    #pprint.pprint(_l_names)
    
    ml_jointHelpers = []
    
    
    b_handleMatch = self.numJoints == len(ml_handles)
    log.info("|{0}| >> jointHelpers | bezierPrerig: {1} | joints: {2} | handles: {3} | branch: {4}".format(
        _str_func, bool(mBezierPrerig), self.numJoints, len(ml_handles), 'handleMatch' if b_handleMatch else 'curve'))
    if b_handleMatch:
        for mHandle in ml_handles:
            mJointHelper = BLOCKSHAPES.addJointHelper(self,size = _size,
                                                      d_nameTags= mHandle.getNameDict(ignore=['cgmType']))
            mJointHelper.p_parent = mGroup
            
            mTrackGroup = mJointHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
            mc.pointConstraint(mHandle.mNode, mTrackGroup.mNode)
            
            mJointHelper.resetAttrs(['tx','ty','tz','rx','ry','rz'])
            
            ml_jointHelpers.append(mJointHelper)
            self.doConnectOut('visJointHandle',"{0}.v".format(mJointHelper.mNode))
            ATTR.set_standardFlags(mJointHelper.mNode,['v'])            
    else:
        for i,pct in enumerate(l_pcts):
            """mLoc = cgmMeta.asMeta(LOC.create(position = CURVES.getPercentPointOnCurve(mDriven.mNode, pct),
                                             name = "pct_{0}_loc".format(i)))"""
            
            
            d_nameTags = _l_names[i]
            mJointHelper = BLOCKSHAPES.addJointHelper(self,size = _size, d_nameTags=d_nameTags)


            mJointHelper.p_position = CURVES.getPercentPointOnCurve(mDriven.mNode, pct)
            mJointHelper.p_parent = mGroup
            mTrackGroup = mJointHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')


            if mBezierPrerig:
                BEZIERIKBLOCK.prerig_attach_to_curve_fraction(mJointHelper, mDriven, mGroupNoTrans, pct)
            else:
                attachToCurve(mJointHelper,mDriven,None,mGroupNoTrans,pct,False)
            
            """
            res_attach = RIGCONSTRAINT.attach_toShape(mTrackGroup.mNode,mDriven.mNode,'conPoint')
            TRANS.parent_set(res_attach[0],mGroupNoTrans.mNode)"""
            
            if _targetCurve:
                mJointHelper.p_position = CURVES.getPercentPointOnCurve(_targetCurve, pct)
            
            
            ml_jointHelpers.append(mJointHelper)
            self.doConnectOut('visJointHandle',"{0}.v".format(mJointHelper.mNode))
            ATTR.set_standardFlags(mJointHelper.mNode,['v'])
            
    #mc.rebuildCurve(mDriven.mNode, d=1, keepControlPoints=0,ch=1,n="reparamRebuild")
    #Aim --------------------------------------------------------------------------
    l_targets = []
    for i,mJointHelper in enumerate(ml_jointHelpers):
        mLoftCurve = mJointHelper.loftCurve
        
        if not mLoftCurve.getMessage('aimGroup'):
            mLoftCurve.doGroup(True,asMeta=True,typeModifier = 'aim')
            
        
        mAimGroup = mLoftCurve.getMessage('aimGroup',asMeta=True)[0]
        
        l_targets.append(mLoftCurve.mNode)
        
        mLoftCurve.v = 0
        
        if mJointHelper == ml_jointHelpers[-1]:
            mc.aimConstraint(ml_jointHelpers[-2].mNode, mAimGroup.mNode, maintainOffset = False,
                             aimVector = [0,0,-1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode, #skip = 'z',
                             worldUpType = 'objectrotation', worldUpVector = [0,1,0])            
        else:
            mc.aimConstraint(ml_jointHelpers[i+1].mNode, mAimGroup.mNode, maintainOffset = False, #skip = 'z',
                             aimVector = [0,0,1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode,
                             worldUpType = 'objectrotation', worldUpVector = [0,1,0])          

    self.msgList_connect('jointHelpers',ml_jointHelpers)
    self.atUtils('create_jointLoft',
                 l_targets,
                 mPrerigNull,
                 'numJoints',
                 degree = 1,
                 baseName = self.cgmName )
    
    self.UTILS.controller_walkChain(self,ml_jointHelpers,'prerig')
    
    #IKMid Handle ---------------------------------------------------------------------
    _trackCurve,l_clusters = CORERIG.create_at([mObj.mNode for mObj in ml_jointHelpers],'linearTrack',baseName = "{0}_drivenCrv".format(self.p_nameBase))
    mCrv = cgmMeta.asMeta(_trackCurve)
    mShape = cgmMeta.asMeta(CURVES.nurbs_curve_shape_get(mCrv.mNode))
    
    """
    _node = mc.rebuildCurve(mCrv.mNode, d=3, keepControlPoints=False,
                            ch=1,s=len(ml_jointHelpers),
                            n="{0}_reparamRebuild".format(mCrv.p_nameBase))
    mc.rename(_node[1],"{0}_reparamRebuild".format(mCrv.p_nameBase))
    """
    mCrv.p_parent = mGroupNoTrans
     
    # Prerig bezier: ikMid helpers are bezier anchors. Joint helpers and interior prerig handles ride
    # the bezier, so following either back would cycle — anchors follow the form-only track curve.
    ml_bezierAnchorMids = []
    mAnchorTrackCurve = None
    if mBezierPrerig:
        ml_bezierAnchorMids = mPrerigNull.msgList_get('ikMidHelpers') or []
        mAnchorTrackCurve = mPrerigNull.getMessageAsMeta('bezierPrerigTrackCurve')
        if not mAnchorTrackCurve:
            log.warning(cgmGEN.logString_msg(
                _str_func, 'no bezierPrerigTrackCurve — ikMid anchors left on joint-helper curve (may cycle)'))

    ml_ikHelpers = mPrerigNull.msgList_get('ikHelpers')

    #for k in ['start','end','mid']:
    for mHandle in ml_ikHelpers:
        #_str = 'ik{0}Handle'.format(CORESTRING.capFirst(k))
        #mHandle = self.getMessageAsMeta(_str)
        if mAnchorTrackCurve and mHandle in ml_bezierAnchorMids:
            attachToCurve(mHandle,mAnchorTrackCurve,None,mGroupNoTrans)
            continue
        attachToCurve(mHandle,mCrv,mShape,mGroupNoTrans)
        
    #Cog
    mHandle = self.getMessageAsMeta('cogHelper')
    if mHandle:
        log.info("cogHelper")    
        attachToCurve(mHandle,mCrv,mShape,mGroupNoTrans)
    
        
    
    if _targetCurve:
        mc.delete(_targetCurve)
    return ml_jointHelpers

    
    
def prerigDelete(self):
    try:
        if self.getMessage('formLoftMesh'):
            mFormLoft = self.getMessage('formLoftMesh',asMeta=True)[0]
            for s in mFormLoft.getShapes(asMeta=True):
                s.overrideDisplayType = 2
            mFormLoft.v = True
            
        #vectorRP ----------------------------------------------
        mVectorRP = self.getMessageAsMeta('vectorRpHelper')
        str_vectorRP = mVectorRP.mNode
        ATTR.set_lock(str_vectorRP,'translate',False)
        mVectorRP.resetAttrs(['tx','ty','tz'])
        ATTR.set_lock(str_vectorRP,'translate',True)        
            
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


def skeleton_check(self):
    if self.getEnumValueString('buildEnd') != 'joint' and self.numJoints < 2:
        log.warning(cgmGEN.logString_msg(
            'skeleton_check',
            '{0} | buildEnd dag with numJoints < 2 yields no skin chain'.format(
                self.p_nameShort)))
    return True

def _segment_ik_module_end_for_dag_follow(self, ml_ikJoints):
    """Module-end ik joint for buildEnd dag end follow (parent of appended ikEnd)."""
    if not ml_ikJoints:
        return None
    if getattr(self, 'str_buildEnd', None) == 'dag':
        m_end = ml_ikJoints[-1].getParent(asMeta=True)
        return m_end or ml_ikJoints[-1]
    return ml_ikJoints[-1]

def skeleton_build(self, forceNew = True):
    #try:
    _short = self.mNode
    _str_func = 'skeleton_build'
    log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
    log.debug("{0}".format(self))
    
    ml_joints = []
    
    mModule = self.atUtils('module_verify')
    
    mRigNull = mModule.rigNull
    if not mRigNull:
        raise ValueError("No rigNull connected")
    
    ml_formHandles = self.msgList_get('formHandles',asMeta = True)
    if not ml_formHandles:
        raise ValueError("No formHandles connected")
    
    ml_jointHelpers = self.msgList_get('jointHelpers',asMeta = True)
    if not ml_jointHelpers:
        raise ValueError("No jointHelpers connected")
    
    #>> If skeletons there, delete ----------------------------------------------------------------------------------- 
    _bfr = mRigNull.msgList_get('moduleJoints',asMeta=True)
    if _bfr:
        log.debug("|{0}| >> Joints detected...".format(_str_func))            
        if forceNew:
            log.debug("|{0}| >> force new...".format(_str_func))                            
            mc.delete([mObj.mNode for mObj in _bfr])
        else:
            return _bfr
    
    
            
    _expected = self.numJoints
    if len(ml_jointHelpers) != _expected:
        return log.error("Joint helper count not found: {0} != expected: {1}. Recreate your joint helpers.".format(len(ml_jointHelpers),_expected))    
    
    
    
    #_baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'baseNames')    

    log.debug("|{0}| >> creating...".format(_str_func))
    
    #_d = self.atBlockUtils('skeleton_getCreateDict', self.numJoints)
    
    
    """
    
    if self.numJoints == self.numControls:
        log.debug("|{0}| >> Control count matches joint ({1})...".format(_str_func,self.numJoints))
        l_pos = []
        for mObj in ml_jointHelpers:
            l_pos.append(mObj.p_position)
    else:
        log.debug("|{0}| >> Generating count ({1})...".format(_str_func,self.numJoints))
        _crv = CURVES.create_fromList(targetList = [mObj.mNode for mObj in ml_jointHelpers])
        l_pos = CURVES.returnSplitCurveList(_crv,self.numJoints)
        mc.delete(_crv)        
        """
    
    mOrientHelper = ml_formHandles[0].orientHelper

    
    #reload(JOINT)
    mVecUp = self.atUtils('prerig_get_upVector')
    
    ml_joints = JOINT.build_chain([mHelper.p_position for mHelper in ml_jointHelpers], parent=True, worldUpAxis= mVecUp)
    

    for i,mJoint in enumerate(ml_joints):
        d = ml_jointHelpers[i].getNameDict(ignore = ['cgmType'])
        d['cgmType'] = 'skinJoint'
        for t,tag in list(d.items()):
            if t and tag:
                mJoint.doStore(t,tag)
        mJoint.doName()
        #mJoint.rename(_l_names[i])
        
    if self.getEnumValueString('buildEnd') != 'joint':
        if len(ml_joints) > 1:
            log.info(cgmGEN.logString_msg(
                _str_func, 'buildEnd dag | removing terminal module joint'))
            ml_joints[-1].delete()
            ml_joints.pop(-1)
        
    #End Fixing --------------------------------
    #if len(ml_handleJoints) > self.numControls:
        #log.debug("|{0}| >> Extra joints, checking last handle".format(_str_func))

    mEndOrient = self.ikEndHandle
    """Don't do this aim thing, Josh, it breaks ray casting"""
    #mEnd = ml_joints[-1]
    #log.debug("|{0}| >> Fixing end: {1}".format(_str_func,mEnd))
    #mEnd.jointOrient = 0,0,0
    #SNAP.aim_atPoint(mEnd.mNode, DIST.get_pos_by_axis_dist(mEndOrient.mNode,'z+'),mode='vector',
    #                 vectorUp=mEndOrient.getAxisVector('y+'))
    #JOINT.freezeOrientation(mEnd.mNode) 
    #-------------------------------------------------------------------------
        
    ml_joints[0].parent = False
    
    #Measured, so joints can differ from jointRadius and its preview: that attr also sizes controls and is left alone
    _radius = self.atUtils('jointRadius_fromFormSections')
    #_radius = DIST.get_distance_between_points(ml_joints[0].p_position, ml_joints[-1].p_position)/ 10
    #MATH.get_space_value(5)

    
    for mJoint in ml_joints:
        mJoint.displayLocalAxis = 1
        mJoint.radius = _radius

    mRigNull.msgList_connect('moduleJoints', ml_joints)
    
    #cgmGEN.func_snapShot(vars())    
    self.atBlockUtils('skeleton_connectToParent')
    for mJnt in ml_joints:mJnt.rotateOrder = 5
    
    if self.getEnumValueString('skeletonMode') == 'floating':
        for mJnt in ml_joints[1:]:
            mJnt.p_parent = ml_joints[0].p_parent
    
    return ml_joints
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


#=============================================================================================================
#>> rig
#=============================================================================================================
#NOTE - self here is a rig Factory....

#d_preferredAngles = {'default':[0,-10, 10]}#In terms of aim up out for orientation relative values, stored left, if right, it will invert
#d_preferredAngles = {'out':10}
d_preferredAngles = {}

d_rotateOrders = {'default':'yxz'}

#Rig build stuff goes through the rig build factory --------------------------------------------

#@cgmGEN.Timer
def rig_prechecks(self):
    try:
        _str_func = 'rig_prechecks'
        log.debug(cgmGEN.logString_start(_str_func))
        log.debug(self)
        
        mBlock = self.mBlock    
        
        #Lever ============================================================================    
        log.debug(cgmGEN._str_subLine)
        str_ikSetup = mBlock.getEnumValueString('ikSetup')
        #if mBlock.scaleSetup and str_ikSetup in ['spline']:
        #    self.l_precheckErrors.append('scaleSetup with spline not ready. Use ribbon if you need scale')
            #return False
            
        str_segmentType = mBlock.getEnumValueString('segmentType')
        if str_segmentType == 'parent' and mBlock.numControls != mBlock.numJoints:
            self.l_precheckErrors.append('segmentType parent requires same number of controls as joints')
            
            
        if mBlock.special_swim and str_segmentType != 'ribbon':
            self.l_precheckErrors.append('Special Swim setup requires segmentType of ribbon')

        if str_segmentType == 'bezier':
            if mBlock.numControls < 2:
                self.l_precheckErrors.append(
                    'segmentType bezier requires at least 2 controls')
            if str_ikSetup == 'bezier':
                self.l_precheckErrors.append(
                    'Bezier/bezier is not a viable path. '
                    'Bezier/Ribbon or Bezier/Parent is recommended')

        if mBlock.getEnumValueString('squashMeasure') == 'pointDist':
            self.l_precheckWarnings.append(
                'squashMeasure pointDist is experimental — prefer arcLength for production rigs.')

        if mBlock.addPivot and not mBlock.addCog:
            self.l_precheckErrors.append('Add pivot requires addCog')
            
        str_settingPlace = mBlock.getEnumValueString('settingsPlace')
        if str_settingPlace == 'cog' and not mBlock.addCog:
            self.l_precheckErrors.append('Settings place is cog and addCog off. Please resolve')
        
        if mBlock.numControls > mBlock.numJoints:
            self.l_precheckErrors.append('More controls ({0}) than joints ({1})'.format(mBlock.numControls, mBlock.numJoints))
        
        if mBlock.ikEndLever:
            self.l_precheckErrors.append('End Lever not ready')
            
        for mObj in mBlock.moduleTarget.rigNull.msgList_get('moduleJoints'):
            if not mObj.p_parent:
                self.l_precheckErrors.append("Joint not parented: {0} | Reskeletonize.".format(mObj.mNode))
                
        #ml = mBlock.moduleTarget.rigNull.msgList_get('moduleJoints',cull=True)
        #if len(ml) != mBlock.numJoints:
        #    self.l_precheckErrors.append('Joint len ({0}) != numJoints setting ({1})'.format(len(ml), mBlock.numJoints))
            
        
            #raise NotImplementedError,"scaleSetup not ready."
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

#@cgmGEN.Timer
def rig_dataBuffer(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_dataBuffer'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        mBlock = self.mBlock
        mModule = self.mModule
        mRigNull = self.mRigNull
        mPrerigNull = mBlock.prerigNull
        ml_formHandles = mBlock.msgList_get('formHandles')
        ml_prerigHandles = mBlock.msgList_get('prerigHandles')
        
        self.ml_formHandles = ml_formHandles
        self.ml_prerigHandles = ml_prerigHandles
        self.mHandleFactory = self.mBlock.asHandleFactory()
        
        self.ml_ikMidHelpers = mPrerigNull.msgList_get('ikMidHelpers')
        self.ml_ikMidControls = []
        self.ml_bezierIKSubControls = []
        self.ml_bezierIKTrackCurves = []
        self.md_bezierIKSubsBySlot = {}
        # Copy of ikJoints for FK/IK blend chain2 point/orient; hips base / buildEnd=dag end follow
        # sets that index to *_ikOrientFrame.
        self.ml_ikBlendUse = None
        # Parallel copy of ikJoints for FK/IK scale blend only — stays on the real ik joint even
        # where ml_ikBlendUse has been swapped to an *_ikOrientFrame (orient frame has no driven scale).
        self.ml_ikScaleUse = None
        
        ml_handleJoints = mPrerigNull.msgList_get('handleJoints')
        mMasterNull = self.d_module['mMasterNull']
        
        self.mRootFormHandle = ml_formHandles[0]
        
        if mBlock.numJoints == 4 and mBlock.numControls == 3:
            log.warning("|{0}| >> Mid control unavilable with count: joint: {1} | controls: {2}".format(_str_func,mBlock.numJoints, mBlock.numControls))  
            mBlock.ikMidSetup = 0
            
        for k in ['segmentType','settingsPlace','ikEndShape','ikEnd','ikBase','ikMidSetup','ribbonAttachEndsToInfluence','segmentStretchBy','squashFactorMode','squashInflateFactorMode','reverseSetup','addPivot','buildEnd']:
            self.__dict__['str_{0}'.format(k)] = ATTR.get_enumValueString(mBlock.mNode,k)
                
        #Vector ====================================================================================
        self.mVec_up = mBlock.atUtils('prerig_get_upVector')
        log.debug("|{0}| >> self.mVec_up: {1} ".format(_str_func,self.mVec_up))
        

        #Initial option checks ============================================================================    
        #if mBlock.scaleSetup:
            #raise NotImplementedError,"Haven't setup scale yet."
        """    
        if mBlock.ikEnd in [2,3,4]:
            raise NotImplementedError,"Haven't setup ik end: {0}".format(ATTR.get_enumValueString(mBlock.mNode,'ikEnd'))"""
        
        #if mBlock.ikSetup > 1:
            #raise NotImplementedError,"Haven't setup ik mode: {0}".format(ATTR.get_enumValueString(mBlock.mNode,'ikSetup'))
        
        log.debug(cgmGEN._str_subLine)
            
        #Squash stretch logic  =================================================================================
        log.debug("|{0}| >> Squash stretch..".format(_str_func))
        self.b_scaleSetup = mBlock.scaleSetup
        
        self.b_squashSetup = False
        
        self.d_squashStretch = {}
        self.d_squashStretchIK = {}
        
        _squashStretch = None
        if mBlock.squash:
            _squashStretch =  mBlock.getEnumValueString('squash')
            self.b_squashSetup = True
        self.d_squashStretch['squashStretch'] = _squashStretch
        
        _squashMeasure = None
        if mBlock.squashMeasure:
            _squashMeasure = mBlock.getEnumValueString('squashMeasure')
        self.d_squashStretch['squashStretchMain'] = _squashMeasure
    
        _driverSetup = None
        if mBlock.ribbonAim:
            _driverSetup =  mBlock.getEnumValueString('ribbonAim')
        self.d_squashStretch['driverSetup'] = _driverSetup
    
        #self.d_squashStretch['additiveScaleEnds'] = mBlock.scaleSetup
        self.d_squashStretch['extraSquashControl'] = mBlock.squashExtraControl
        self.d_squashStretch['squashFactorMax'] = mBlock.squashFactorMax
        self.d_squashStretch['squashFactorMin'] = mBlock.squashFactorMin
        _f_inf_min, _f_inf_max = BEZIERIKBLOCK.block_squash_inflate_factor_min_max(
            mBlock)
        self.d_squashStretch['squashInflateFactorMin'] = _f_inf_min
        self.d_squashStretch['squashInflateFactorMax'] = _f_inf_max
        if (mBlock.hasAttr('squashInflateFactorMode')
                or mBlock.hasAttr('inflateFactorMode')
                or mBlock.hasAttr('squashInflateFactorMax')
                or mBlock.hasAttr('inflateFactorMax')):
            self.d_squashStretch['squashInflateFactorMode'] = (
                BEZIERIKBLOCK.block_squash_inflate_factor_mode(mBlock, 'midPeak'))
        
        log.debug("|{0}| >> self.d_squashStretch..".format(_str_func))    
        #pprint.pprint(self.d_squashStretch)
        
        #Check for mid control and even handle count to see if w need an extra curve
        if mBlock.ikMidSetup:
            #if MATH.is_even(mBlock.numControls):
            self.d_squashStretchIK['sectionSpans'] = 2
                
        if self.d_squashStretchIK:
            log.debug("|{0}| >> self.d_squashStretchIK..".format(_str_func))    
            #pprint.pprint(self.d_squashStretchIK)
        
        
        if not self.b_scaleSetup:
            pass
        
        log.debug("|{0}| >> self.b_scaleSetup: {1}".format(_str_func,self.b_scaleSetup))
        log.debug("|{0}| >> self.b_squashSetup: {1}".format(_str_func,self.b_squashSetup))
        
        log.debug(cgmGEN._str_subLine)
        
        #Frame Handles =============================================================================
        self.mToe = False
        self.mBall = False
        self.int_handleEndIdx = -1
        self.b_ikNeedEnd = False
        l= []
        
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')
        log.debug("|{0}| >> IK End: {1}".format(_str_func,str_ikEnd))
        
        if str_ikEnd in ['foot','hand']:
            raise NotImplemented("not done")
        elif str_ikEnd in ['tipEnd','tipBase']:
            log.debug("|{0}| >> tip setup...".format(_str_func))
            if str_ikEnd == 'tipEnd':
                if mBlock.buildEnd == 0:
                    self.b_ikNeedEnd = True
                    log.debug("|{0}| >> Need IK end joint".format(_str_func))
            elif str_ikEnd == 'tipBase':
                if mBlock.buildEnd == 1:
                    self.int_handleEndIdx -=1

        ml_moduleJoints = mRigNull.msgList_get('moduleJoints', asMeta=True) or []
        len_moduleJoints = len(ml_moduleJoints)
        len_prerigHandles = len(ml_prerigHandles) if ml_prerigHandles else 0

        if len_prerigHandles > len_moduleJoints and len_moduleJoints < 3:
            self.b_ikNeedEnd = True

        if mBlock.numControls <= 2 and len_moduleJoints <= 2 and len_moduleJoints == 1:
            self.b_ikNeedEnd = True

        if (mBlock.ikSetup
                and self.str_buildEnd == 'dag'
                and len_moduleJoints):
            ml_jointHelpers = mBlock.msgList_get('jointHelpers', asMeta=True) or []
            if len(ml_jointHelpers) > len_moduleJoints:
                self.b_ikNeedEnd = True
                log.info(cgmGEN.logString_msg(
                    _str_func,
                    'buildEnd dag | IK need end joint | jointHelpers {0} > moduleJoints {1}'.format(
                        len(ml_jointHelpers), len_moduleJoints)))

        log.debug("|{0}| >> IK Need End | self.b_ikNeedEnd: {1} ".format(
            _str_func, self.b_ikNeedEnd))
                    
        log.debug("|{0}| >> self.int_handleEndIdx: {1}".format(_str_func,self.int_handleEndIdx))
        
        
        
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
        log.debug("|{0}| >> IK Base: {1}".format(_str_func,str_ikBase))    
        self.int_segBaseIdx = 0
        if str_ikBase in ['hips','head']:
            self.int_segBaseIdx = 1
        log.debug("|{0}| >> self.int_segBaseIdx: {1}".format(_str_func,self.int_segBaseIdx))
        
        log.debug(cgmGEN._str_subLine)
        
        
        #Lever ============================================================================    
        _b_lever = False
        self.b_leverJoint = False
        ml_formHandlesUse = copy.copy(ml_formHandles)
        ml_fkShapeHandles = copy.copy(ml_prerigHandles)
        self.mRootFormHandle = ml_formHandles[0]
        """
        if mBlock.buildLeverBase:
            _b_lever = True        
            if mBlock.hasLeverJoint:
                self.b_leverJoint = True
            else:
                log.debug("|{0}| >> Need leverJoint | self.b_leverJoint ".format(_str_func))
            self.mRootFormHandle = ml_formHandles[1]
            ml_formHandlesUse = ml_formHandlesUse[1:]
            
            ml_fkShapeHandles = ml_fkShapeHandles[1:]"""
        self.b_lever = _b_lever
            
        self.ml_fkShapeTargets = ml_fkShapeHandles

        self.int_formHandleMidIdx = MATH.get_midIndex(len(ml_formHandlesUse))
        self.mMidFormHandle = ml_formHandles[self.int_formHandleMidIdx]
            
        log.debug("|{0}| >> Lever: {1}".format(_str_func,self.b_lever))    
        log.debug("|{0}| >> self.mRootFormHandle : {1}".format(_str_func,self.mRootFormHandle))
        log.debug("|{0}| >> self.mMidFormHandle : {1}".format(_str_func,self.mMidFormHandle))    
        log.debug("|{0}| >> Mid self.int_formHandleMidIdx idx: {1}".format(_str_func,self.int_formHandleMidIdx))
        
        
        

        mid = MATH.get_midIndex(mBlock.numControls)
        self.int_handleMidIdx = mid
        
        log.debug("|{0}| >> Mid self.int_handleMidIdx idx: {1}".format(_str_func,
                                                                       self.int_handleMidIdx))        
    
        #Pivot checks ============================================================================
        mPivotHolderHandle = ml_formHandles[-1]
        self.b_pivotSetup = False
        self.mPivotHelper = False
        if mPivotHolderHandle.getMessage('pivotHelper'):
            log.debug("|{0}| >> Pivot setup needed".format(_str_func))
            self.b_pivotSetup = True
            self.mPivotHelper = mPivotHolderHandle.getMessageAsMeta('pivotHelper')
            log.debug(cgmGEN._str_subLine)
            
        #FollowParent ============================================================================
        self.b_followParentBank = False
        self.mPivotResult_moduleParent = False
        if mBlock.followParentBank:
            mModuleParent = self.d_module['mModuleParent']
            if mModuleParent:
                mPivotResult_moduleParent = mModuleParent.rigNull.getMessageAsMeta('pivotResultDriver')
                if mPivotResult_moduleParent:
                    self.mPivotResult_moduleParent = mPivotResult_moduleParent
                    self.b_followParentBank = True
        log.debug("|{0}| >> Follow parentBank | self.b_followParentBank: {1} ".format(_str_func,self.b_followParentBank))
        log.debug("|{0}| >> Follow parentBank | self.mPivotResult_moduleParent: {1} ".format(_str_func,self.mPivotResult_moduleParent))
        log.debug(cgmGEN._str_subLine)
        
        
        #Offset ============================================================================    
        str_offsetMode = ATTR.get_enumValueString(mBlock.mNode,'offsetMode')
        if not mBlock.offsetMode:
            log.debug("|{0}| >> default offsetMode...".format(_str_func))
            self.v_offset = self.mPuppet.atUtils('get_shapeOffset') * mBlock.controlOffsetMult
        else:
            str_offsetMode = ATTR.get_enumValueString(mBlock.mNode,'offsetMode')
            log.debug("|{0}| >> offsetMode: {1}".format(_str_func,str_offsetMode))
            
            l_sizes = []
            for mHandle in ml_formHandles:
                #_size_sub = SNAPCALLS.get_axisBox_size(mHandle)
                #l_sizes.append( MATH.average(_size_sub[1],_size_sub[2]) * .1 )
                _size_sub = POS.get_bb_size(mHandle,True)
                l_sizes.append( MATH.average(_size_sub) * .1 )            
            self.v_offset = MATH.average(l_sizes)
            #_size_midHandle = SNAPCALLS.get_axisBox_size(ml_formHandles[self.int_handleMidIdx])
            #self.v_offset = MATH.average(_size_midHandle[1],_size_midHandle[2]) * .1        
        log.debug("|{0}| >> self.v_offset: {1}".format(_str_func,self.v_offset))    
        
        
        #DynParents =============================================================================
        #reload(self.UTILS)
        self.UTILS.get_dynParentTargetsDat(self)
        if self.b_followParentBank and self.mPivotResult_moduleParent:
            self.ml_dynParentsAbove.insert(0, self.mPivotResult_moduleParent)
            self.ml_dynParentsAbove = LISTS.get_noDuplicates(self.ml_dynParentsAbove)
    
        #rotateOrder =============================================================================
        _str_orientation = self.d_orientation['str']
        #self.rotateOrder = "{0}{1}{2}".format(_str_orientation[1],_str_orientation[2],_str_orientation[0])
        self.rotateOrder_IK = "{}{}{}".format(_str_orientation[0],_str_orientation[2],_str_orientation[1])
        self.rotateOrder_FK = "{}{}{}".format(_str_orientation[1],_str_orientation[2],_str_orientation[0])
        
        log.debug("|{}| >> rotateOrder | fk: {} | ik: {}".format(_str_func,self.rotateOrder_FK, self.rotateOrder_IK))
    
        log.debug(cgmGEN._str_subLine)
        
        #mainRot axis =============================================================================
        """For twist stuff"""
        #_mainAxis = ATTR.get_enumValueString(mBlock.mNode,'mainRotAxis')
        #_axis = ['aim','up','out']
        #if _mainAxis == 'up':
        #    _upAxis = 'out'
        #else:
        #    _upAxis = 'up'
        self.v_twistUp = self.d_orientation.get('vectorOut')
    
        #self.v_twistUp = self.d_orientation.get('vector{0}'.format(_mainAxis.capitalize()))
        log.debug("|{0}| >> twistUp | self.v_twistUp: {1}".format(_str_func,self.v_twistUp))
    
        log.debug(cgmGEN._str_subLine)            
    
        return True
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

#@cgmGEN.Timer
def rig_skeleton(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_skeleton'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)    
        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        ml_jointsToConnect = []
        ml_jointsToHide = []
        ml_blendJoints = []
        ml_joints = mRigNull.msgList_get('moduleJoints')
        self.d_joints['ml_moduleJoints'] = ml_joints
        
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')        
        str_ikSetup = ATTR.get_enumValueString(mBlock.mNode,'ikSetup')        
        
        #reload(BLOCKUTILS)
        BLOCKUTILS.skeleton_pushSettings(ml_joints,self.d_orientation['str'],
                                         self.d_module['mirrorDirection'],
                                         d_rotateOrders)#, d_preferredAngles)
        
        
        log.debug("|{0}| >> rig chain...".format(_str_func))              
        ml_rigJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock, ml_joints, 'rig', self.mRigNull,'rigJoints',blockNames=True)
        #pprint.pprint(ml_rigJoints)
        
        #...fk chain -------------------------------------------------------------------------------------
        log.debug("|{0}| >> fk_chain".format(_str_func))
        if mBlock.numControls == mBlock.numJoints:
             ml_fkJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock, ml_joints, 'fk', self.mRigNull, 'fkJoints')
        else:
            ml_fkJoints = BLOCKUTILS.skeleton_buildHandleChain(mBlock,'fk','fkJoints',mOrientHelper=mBlock.defineRpHelper)
        ml_jointsToHide.extend(ml_fkJoints)
        
        ml_controlsFK = copy.copy(ml_fkJoints)
        if self.str_ikBase in ['hips','head']:
            log.debug("|{0}| >> FK hips. no shape on frame...".format(_str_func))
            
            mFKpelvis = ml_fkJoints[1].doDuplicate(parentOnly = True)
            mFKpelvis.doCopyNameTagsFromObject(ml_fkJoints[0].mNode)
            if mFKpelvis.getMayaAttr('cgmIterator'):
                ATTR.delete(mFKpelvis.mNode, 'cgmIterator')
                
            mFKpelvis.p_parent = False            
            ml_fkJoints[0].p_parent = mFKpelvis
            #ml_fkJoints[0].doStore('cgmName',"{}_driver".format(ml_fkJoints[0].cgmName))
            #ml_fkJoints[0].doName()
            
            ml_fkJoints[1].p_parent = False
            
            ml_controlsFK[0] = mFKpelvis
            mFKpelvis.doName()
            
        mRigNull.msgList_connect('controlsFK',ml_controlsFK)
        mk_fkUse = ml_fkJoints
        
        
        if self.str_reverseSetup in ['fkOnly']:
            #...fk chain -------------------------------------------------------------------------------------
            ml_fkBlend = BLOCKUTILS.skeleton_buildHandleChain(mBlock,'fkBlend','fkBlendJoints')
            mk_fkUse = ml_fkBlend
            
            ml_jointsToHide.extend(ml_fkBlend)
            
            #...fk chain -------------------------------------------------------------------------------------
            log.debug("|{0}| >> reverse chain".format(_str_func))            
            ml_fkReverse = BLOCKUTILS.skeleton_buildHandleChain(mBlock,'fkReverseDriver','fkReverseDrivers')
            ml_jointsToHide.extend(ml_fkReverse)
            
            
            ml_fkReverse.reverse()
            for mObj in ml_fkReverse:
                mObj.p_parent = False
            for i,mObj in enumerate(ml_fkReverse):
                if i:
                    mObj.p_parent = ml_fkReverse[i-1]
            
            #Make the control chain
            ml_fkReverseCon = BLOCKUTILS.skeleton_buildHandleChain(mBlock,'fkReverse','fkReverseControls')
            ml_jointsToHide.extend(ml_fkReverseCon)
            ml_fkReverseCon.reverse()
            for mObj in ml_fkReverseCon:
                mObj.p_parent = False
            for i,mObj in enumerate(ml_fkReverseCon):
                if i:
                    mObj.doSnapTo(ml_fkReverse[i-1])
                    mObj.p_parent = ml_fkReverseCon[i-1]
            for i,mObj in enumerate(ml_fkReverse):
                mObj.p_parent = ml_fkReverseCon[i]
            
            JOINT.freezeOrientation(ml_fkReverseCon)
            

        #Followbase ============================================================
        if self.b_followParentBank:
            log.debug("|{0}| >> followParentBank joints...".format(_str_func)+'-'*40)
            
            ml_jointHelpers = mBlock.msgList_get('jointHelpers',asMeta=True)
            if not ml_jointHelpers:
                raise ValueError("No jointHelpers connected")
            ml_formHandles = mBlock.msgList_get('formHandles',asMeta=True)
            
            mFollowBase = cgmMeta.validateObjArg(mc.joint(),setClass=True)
            mFollowBase.p_parent = False
            mFollowBase.p_position = mk_fkUse[0].p_position
            
            mFollowMid = mFollowBase.doDuplicate(po=True)
            if mBlock.buildEnd == 1:
                _idxUse = -1
            else:
                _idxUse = -2
            if len(ml_jointHelpers) >= abs(_idxUse):
                mFollowMid.p_position = ml_jointHelpers[_idxUse].p_position
            else:
                mFollowMid.p_position = ml_jointHelpers[self.int_handleEndIdx].p_position
            mFollowMid.p_parent = mFollowBase
            
            mFollowEnd = mFollowBase.doDuplicate(po=True)
            mFollowEnd.p_position = ml_formHandles[-1].p_position
            mFollowEnd.p_parent = mFollowMid
            
            JOINT.orientChain([mFollowBase.mNode, mFollowMid, mFollowEnd.mNode],
                              worldUpAxis=self.mVec_up)
            
            l_tags = ['start','mid','end']
            for i,mJnt in enumerate([mFollowBase,mFollowMid,mFollowEnd]):
                mJnt.doStore('cgmName',self.d_module['partName'] + '_followBase')
                BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mJnt)
                mJnt.doStore('cgmType',l_tags[i])
                mJnt.doName()
            
            mFollowEnd.doName()
            ml_followJoints = [mFollowBase,mFollowMid,mFollowEnd]
            mRigNull.msgList_connect('followParentBankJoints', [mFollowBase,mFollowMid,mFollowEnd])
            ml_jointsToConnect.extend(ml_followJoints)
        
        #...fk chain ------------------------------------------------------------------------------------
        if mBlock.ikSetup:
            log.debug("|{0}| >> ikSetup on. Building blend and IK chains...".format(_str_func))  
            ml_blendJoints = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'blend','blendJoints')
            ml_ikJoints = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'ik','ikJoints')
            ml_jointsToConnect.extend(ml_ikJoints)
            ml_jointsToHide.extend(ml_blendJoints)
            
            #BLOCKUTILS.skeleton_pushSettings(ml_ikJoints,self.d_orientation['str'],
            #                                 self.d_module['mirrorDirection'],
            #                                 d_rotateOrders, d_preferredAngles)
            
            for i,mJnt in enumerate(ml_ikJoints):
                if mJnt not in [ml_ikJoints[0],ml_ikJoints[-1]]:
                    mJnt.preferredAngle = mJnt.jointOrient

            if self.b_ikNeedEnd:
                log.info(cgmGEN.logString_msg(
                    _str_func, 'Creating IK end joint | b_ikNeedEnd'))
                ml_prerigHandles = mBlock.msgList_get('prerigHandles', asMeta=True) or []
                ml_jointHelpers = mBlock.msgList_get('jointHelpers', asMeta=True) or []
                if ml_jointHelpers and len(ml_jointHelpers) > len(ml_ikJoints):
                    mEndSource = ml_jointHelpers[-1]
                elif ml_prerigHandles:
                    mEndSource = ml_prerigHandles[-1]
                else:
                    mEndSource = None
                if not mEndSource:
                    log.warning(cgmGEN.logString_msg(
                        _str_func, 'b_ikNeedEnd set but no end source for IK joint'))
                else:
                    mEndIK = mEndSource.doCreateAt('joint', setClass=True)
                    mEndIK.p_parent = ml_ikJoints[-1]
                    ml_ikJoints.append(mEndIK)
                    mEndIK.rotate = 0, 0, 0
                    JOINT.orientChain(
                        ml_ikJoints[-1:],
                        relativeOrient=False,
                        worldUpAxis=self.mVec_up)
                    mRigNull.msgList_connect('ikJoints', ml_ikJoints)
                    
            
        #cgmGEN.func_snapShot(vars())
        """
        if mBlock.numControls > 1:
            log.debug("|{0}| >> Handles...".format(_str_func))            
            ml_segmentHandles = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'handle','handleJoints',clearType=True)
            if mBlock.ikSetup:
                for i,mJnt in enumerate(ml_segmentHandles):
                    mJnt.parent = ml_blendJoints[i]
            else:
                for i,mJnt in enumerate(ml_segmentHandles):
                    mJnt.parent = ml_fkJoints[i]
                    """
        _ikSetup = mBlock.getEnumValueString('ikSetup')
        
        if mBlock.ikSetup > 1:#...ribbon/spline
            if _ikSetup != 'bezier':
                log.debug("|{0}| >> IK Drivers...".format(_str_func))
                ml_ribbonIKDrivers = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,ml_ikJoints, None, mRigNull,'ribbonIKDrivers', cgmType = 'ribbonIKDriver', indices=[0,-1])

                for i,mJnt in enumerate(ml_ribbonIKDrivers):
                    mJnt.parent = False

                    mTar = ml_blendJoints[0]
                    if i == 0:
                        mTar = ml_blendJoints[0]
                    else:
                        mTar = ml_blendJoints[-1]

                    mJnt.doCopyNameTagsFromObject(mTar.mNode,ignore=['cgmType'])
                    mJnt.doName()


                for i,mObj in enumerate(ml_ribbonIKDrivers):
                    if not i:
                        mObj.doSnapTo(mBlock.ikStartHandle)
                    else:
                        mObj.doSnapTo(mBlock.ikEndHandle)

                ml_jointsToConnect.extend(ml_ribbonIKDrivers)
            else:
                log.debug("|{0}| >> ikSetup bezier: skip ribbonIKDrivers".format(_str_func))

            self.ml_ikMidControls = []            
            if self.ml_ikMidHelpers:
                for i,mHelper in enumerate(self.ml_ikMidHelpers):
                    log.debug("|{0}| >> Creating ik mid control...".format(_str_func))  
                    #Lever...
                    mMidIK = mHelper.doCreateAt('joint')#ml_rigJoints[0]
                    _nameSet = NAMETOOLS.combineDict( mBlock.getNameDict(ignore=['cgmType']))                    
                    
                    mMidIK.doStore('cgmName', '{}_midIK_{}'.format(_nameSet,i))
                    mMidIK.p_parent = False
                    mMidIK.doName()
                
                    JOINT.freezeOrientation(mMidIK.mNode)
                    
                    mRigNull.connectChildNode(mMidIK,'controlSegMid_{}_IK'.format(i),'rigNull')
                    
                    self.ml_ikMidControls.append(mMidIK)
                mRigNull.msgList_connect('controlSegMidIK',self.ml_ikMidControls)
            
            """
            #Add base joint for now...
            #if _ikSetup in ['spline','curve']:
            if mBlock.ikBaseExtend:
                log.debug("|{0}| >> Creating controlBaseExtendIK...".format(_str_func))  
                mBaseExtendIK = ml_joints[1].doCreateAt('joint')#ml_rigJoints[0]
                _nameSet = NAMETOOLS.combineDict( mBlock.getNameDict(ignore=['cgmType']))
                
                mBaseExtendIK.doStore('cgmName', '{0}_baseExtend'.format(_nameSet))
                mBaseExtendIK.p_parent = False
                mBaseExtendIK.doName()
                JOINT.freezeOrientation(mBaseExtendIK.mNode)
                
                mRigNull.connectChildNode(mBaseExtendIK,'controlBaseExtendIK','rigNull')
            
            if mBlock.ikEndExtend:
                #Add base joint for now...
                log.debug("|{0}| >> Creating controlEndExtendIK...".format(_str_func))  
                mEndExtendIK = ml_joints[-2].doCreateAt('joint')#ml_rigJoints[0]
                _nameSet = NAMETOOLS.combineDict( mBlock.getNameDict(ignore=['cgmType']))
                
                mEndExtendIK.doStore('cgmName', '{0}_endExtend'.format(_nameSet))
                mEndExtendIK.p_parent = False
                mEndExtendIK.doName()
                
                JOINT.freezeOrientation(mEndExtendIK.mNode)
                
                mRigNull.connectChildNode(mEndExtendIK,'controlEndExtendIK','rigNull')            
            """
            
        
            
        if self.str_segmentType != 'parent':#mBlock.numJoints > mBlock.numControls or self.b_squashSetup:# or str_ikSetup == 'ribbon':
            log.debug("|{0}| >> Handles...".format(_str_func))            
            ml_segmentHandles = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'handle','handleJoints',clearType=True)
            if mBlock.ikSetup:
                for i,mJnt in enumerate(ml_segmentHandles):
                    mJnt.parent = ml_blendJoints[i]
            else:
                for i,mJnt in enumerate(ml_segmentHandles):
                    mJnt.parent = mk_fkUse[i]        
            
            
            log.debug("|{0}| >> segment necessary...".format(_str_func))
                
            ml_segmentChain = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,ml_joints, None, mRigNull,'segmentJoints', cgmType = 'segJnt',blockNames=True)
            for i,mJnt in enumerate(ml_rigJoints):
                mJnt.parent = ml_segmentChain[i]
                mJnt.connectChildNode(ml_segmentChain[i],'driverJoint','sourceJoint')#Connect
            ml_jointsToHide.extend(ml_segmentChain)
        else:
            log.debug("|{0}| >> Simple setup. Parenting rigJoints to blend...".format(_str_func))
            ml_rigParents = mk_fkUse
            if ml_blendJoints:
                ml_rigParents = ml_blendJoints
            for i,mJnt in enumerate(ml_rigJoints):
                mJnt.parent = ml_rigParents[i]
                
            if str_ikBase in ['hips','head']:
                if BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock):
                    log.debug("|{0}| >> hips bezier: skip handleJoints at fk index 1".format(
                        _str_func))
                else:
                    log.debug("|{0}| >> Simple setup. Need single handle.".format(_str_func))
                    ml_segmentHandles = BLOCKUTILS.skeleton_buildDuplicateChain(
                        mBlock,
                        mk_fkUse,
                        'handle', mRigNull,
                        'handleJoints',
                        cgmType='handle', indices=[1])
                
            
        if mBlock.ikSetup and self.b_squashSetup:
            BEZIERIKBLOCK.squash_ik_fk_blend_segment_scale_compensate(
                self, ml_ikJoints, ml_fkJoints, ml_blendJoints)

        #Mirror if side...
        if self.d_module['mirrorDirection'] == 'Left':
            log.debug("|{0}| >> Mirror direction ...".format(_str_func))
            ml_fkAttachJoints = BUILDUTILS.joints_mirrorChainAndConnect(self, mk_fkUse)
            ml_jointsToHide.extend(ml_fkAttachJoints)
           
        
        #...joint hide -----------------------------------------------------------------------------------
        for mJnt in ml_jointsToHide:
            try:
                mJnt.drawStyle =2
            except:
                mJnt.radius = .00001
                
        #...connect... 
        self.fnc_connect_toRigGutsVis( ml_jointsToConnect )        
        #cgmGEN.func_snapShot(vars())     
        return True
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

#@cgmGEN.Timer
def rig_shapes(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_shapes'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)
        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        
        ml_formHandles = mBlock.msgList_get('formHandles')
        ml_prerigHandleTargets = mBlock.atBlockUtils('prerig_getHandleTargets')
        ml_fkJoints = mRigNull.msgList_get('fkJoints')
        ml_controlsFK = mRigNull.msgList_get('controlsFK')
        ml_ikJoints = mRigNull.msgList_get('ikJoints',asMeta=True)
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        ml_rigJoints = self.mRigNull.msgList_get('rigJoints')
        
        mIKEnd = ml_prerigHandleTargets[-1]
        ml_prerigHandles = mBlock.msgList_get('prerigHandles')
        
        _side = mBlock.atUtils('get_side')
        _short_module = self.mModule.mNode
        str_ikBase = self.str_ikBase
        str_ikEnd = self.str_ikEnd
        str_ikEndShape = self.str_ikEndShape
        str_ikSetup = ATTR.get_enumValueString(mBlock.mNode,'ikSetup')        
        
        mHandleFactory = mBlock.asHandleFactory()
        mOrientHelper = ml_prerigHandles[0].orientHelper
        
        #_size = 5
        #_size = MATH.average(mHandleFactory.get_axisBox_size(ml_prerigHandles[0].mNode))
        _jointOrientation = self.d_orientation['str']
        
        ml_joints = self.d_joints['ml_moduleJoints']
        
        #Our base size will be the average of the bounding box sans the largest
        _bbSize = TRANS.bbSize_get(mBlock.getMessage('prerigLoftMesh')[0],shapes=True)
        _bbSize.remove(max(_bbSize))
        _size = MATH.average(_bbSize)        
        _offset = self.v_offset
        mCog = False
        
        #Figure out our handle targets...
        
        # Left fkJoints are flipped 180 for FK mirror behavior. IK controls register an unflipped
        # mirrorAxis, so they build from the unflipped fkAttach copies. Centre/Right have none.
        ml_handleTargets = self.mRigNull.msgList_get('fkAttachJoints') or ml_fkJoints
        
        ml_fkCastTargets = self.mRigNull.msgList_get('fkAttachJoints')
        if not ml_fkCastTargets:
            ml_fkCastTargets = copy.copy(ml_fkJoints)
        if mBlock.buildEnd == 1 and len(ml_fkCastTargets) > 1:
            ml_fkCastTargets = copy.copy(ml_fkCastTargets)
            ml_fkCastTargets.pop(-1)
            
            
        #...get our aim vector ----------------------------------------------------------------------
        d_orients = self.d_orientation
        _castVector = mBlock.getEnumValueString('castVector')
        _aimVector = d_orients.get('vector{0}'.format(CORESTRING.capFirst(_castVector)))        

        #FK Shapes (before IK / mid IK so bezier can size from cast cross-section) =============
        ml_fkShapes = self.atBuilderUtils('shapes_fromCast',
                                          targets = ml_fkCastTargets,
                                          offset = _offset,
                                          aimVector = _aimVector,
                                          mode = 'frameHandle')

        #controlSegMidIK... =============================================================================
        for i,mHelper in enumerate(self.ml_ikMidControls):
            if str_ikSetup != 'bezier':
                RIGSHAPES.ik_segMid(self,mHelper)
                CORERIG.shapeParent_in_place(mHelper.mNode, self.ml_ikMidHelpers[i].mNode, False)
            
            
        """    
        mControlSegMidIK = mRigNull.getMessageAsMeta('controlSegMidIK')
        if mControlSegMidIK:
            RIGSHAPES.ik_segMid(self,mControlSegMidIK)
            
        
        mControlEndExtendIK = mRigNull.getMessageAsMeta('controlEndExtendIK')
        if mControlEndExtendIK:
            RIGSHAPES.ik_segMid(self,mControlEndExtendIK)
            mControlEndExtendIK.p_parent = False
            
        mControlBaseExtendIK = mRigNull.getMessageAsMeta('controlBaseExtendIK')
        if mControlBaseExtendIK:
            RIGSHAPES.ik_segMid(self,mControlBaseExtendIK)                
            mControlBaseExtendIK.p_parent = False
            """
        #Root...=============================================================================
        mRoot = RIGSHAPES.rootOrCog(self)
        
        
        #Settings...=============================================================================
        if ml_blendJoints:
            ml_targets = ml_blendJoints
        else:
            ml_targets = ml_fkCastTargets
            
        mSettings = RIGSHAPES.settings(self,mBlock.getEnumValueString('settingsPlace'),ml_targets)
        
        
        #Direct Controls...=============================================================
        RIGSHAPES.direct(self,ml_rigJoints)
        
        
        #Handles...=============================================================
        str_segmentType = self.str_segmentType
        ml_handleJoints = self.mRigNull.msgList_get('handleJoints')
        if ml_handleJoints:
            if str_segmentType == 'bezier':
                if BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock):
                    log.debug("|{0}| >> ikSetup bezier + segmentType bezier: "
                              "skip handle-joint bezier shapes".format(_str_func))
                else:
                    BEZIERIKBLOCK.rig_shapes_bezier_segment_handles(
                        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory)
            elif (str_ikSetup == 'bezier'
                    or BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock)):
                log.debug("|{0}| >> ikSetup bezier: skip segment_handles on handleJoints".format(
                    _str_func))
            else:
                RIGSHAPES.segment_handles(self, ml_handleJoints)
        
        if mBlock.ikSetup:
            #reload(RIGSHAPES)
            #IK Shapes=====================================================================
            #IK End ---------------------------------------------------------------------------------
            d_ikEnd = {}
            if mBlock.ikSetup:
                if str_ikEndShape == 'locator':
                    d_ikEnd = {'shapeArg':'locatorForm'}
                elif str_ikEndShape == 'cast':
                    d_ikEnd = {'shapeArg': 'cast'}
                else:
                    d_ikEnd = {'shapeArg':str_ikEndShape}
                    
                #print str_ikEnd
                RIGSHAPES.ik_end(
                    self, str_ikEnd, ml_handleTargets, ml_rigJoints, ml_fkShapes,
                    ml_ikJoints, ml_fkJoints, ml_fkCastTargets=ml_fkCastTargets, **d_ikEnd)
        
        
            if mBlock.ikBase:
                RIGSHAPES.ik_base(self,None,ml_handleTargets,ml_fkShapes)
                
            if str_ikSetup == 'rp':
                RIGSHAPES.ik_rp(self,None,ml_ikJoints)

            if str_ikSetup == 'bezier':
                _b_bezier_hips_chain = (
                    BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock))
                _b_shared_module_bezier = (
                    BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock))
                if _b_bezier_hips_chain:
                    BEZIERIKBLOCK.rig_shapes_bezier_segment_hips_chain_mains(
                        self, ml_fkJoints, ml_fkShapes, mHandleFactory,
                        ml_ikJoints=ml_ikJoints)
                    BEZIERIKBLOCK.rig_shapes_bezier_ik_apply_from_fk(
                        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory,
                        skip_base_end=True)
                elif str_segmentType == 'parent' or _b_shared_module_bezier:
                    BEZIERIKBLOCK.rig_shapes_bezier_ik_apply_from_fk(
                        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory,
                        use_prerig_names=True)
                if (_b_bezier_hips_chain
                        or str_segmentType == 'parent'
                        or _b_shared_module_bezier):
                    BEZIERIKBLOCK.rig_shapes_bezier_ik_subs(
                        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory)
            
        #FK...=======================================================================
        log.debug("|{0}| >> FK...".format(_str_func))
        #ml_fkShapesSimple = self.atBuilderUtils('shapes_fromCast',
        #                                        ml_fkCastTargets,
        #                                        offset = _offset,
        #                                        mode = 'frameHandle')        
        for i,mCrv in enumerate(ml_fkShapes):
            mJnt = ml_controlsFK[i]
            #CORERIG.match_orientation(mCrv.mNode,mJnt.mNode)
            
            #if i == 0 and str_ikBase in ['hips','head']:
            #    log.debug("|{0}| >> FK hips. no shape on frame...".format(_str_func))
                #mCrv.delete()
                #continue
                
            #    mJnt.doSnapTo(ml_fkJoints[1])
            #else:
            mHandleFactory.color(mCrv.mNode, controlType = 'main')        
            CORERIG.shapeParent_in_place(mJnt.mNode,mCrv.mNode, True, replaceShapes=True)
                
        #Reverse...
        ml_fkReverseControls = mRigNull.msgList_get('fkReverseControls')
        if ml_fkReverseControls:
            #ml_fkShapes.reverse()
            for i,mJnt in enumerate(ml_fkReverseControls):
                """
                if i == 0 and str_ikBase in ['hips','head']:
                    log.debug("|{0}| >> FK hips. no shape on frame...".format(_str_func))
                    #mCrv.delete()
                    continue
                else:"""
                #mHandleFactory.color(mCrv.mNode, controlType = 'main')
                # buildEnd=joint drops the end cast target, but the end reverse control is the reverse chain root and needs a shape.
                if i < len(ml_fkShapes):
                    mShapeSource = ml_fkShapes[i]
                else:
                    mShapeSource = ml_fkShapes[-1]
                CORERIG.shapeParent_in_place(mJnt.mNode,mShapeSource.mNode, True, replaceShapes=True)



        for mShape in ml_fkShapes:
            try:mShape.delete()
            except:pass
            
        #FollowParent =============================================================================
        if self.b_followParentBank:
            log.debug("|{0}| >> follow parent handle...".format(_str_func))
            ml_followParentBankJoints = mRigNull.msgList_get('followParentBankJoints')
    
            mDag = ml_followParentBankJoints[-1].doCreateAt(setClass=True)
    
            _ik_shape = CURVES.create_fromName('cube', size =[s*.75 for s in [_size,_size,_size]])
            SNAP.go(_ik_shape,mDag.mNode)
    
            CORERIG.shapeParent_in_place(mDag.mNode, _ik_shape,False)
    
            mDag.doStore('cgmName',self.d_module['partName'] + '_followBank')
            BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mDag)
            mDag.doStore('cgmTypeModifier','ik')
            mDag.doName()
            mHandleFactory.color(mDag.mNode, controlType = 'sub')
    
            self.mRigNull.connectChildNode(mDag,'controlFollowParentBank','rigNull')
            log.debug(cgmGEN._str_subLine)
            
        #Pivots =======================================================================================
        if mBlock.getMessage('pivotHelper'):
            if self.str_addPivot == 'wobbleOnly':
                #_l = ['center','front','spin','tilt']
                _l = ['spin','tilt','center']
                RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l)
            elif self.str_addPivot == 'wobbleAdd':
                _l  = ['center','back','front','left','right','spin','tilt']
                RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l)            
            elif self.str_addPivot == 'ballRotate':
                _l  = ['spin','tilt']
                RIGSHAPES.pivotShapes(self,mBlock.pivotHelper, _l, mode = 'ballRotate')  
            else:
                RIGSHAPES.pivotShapes(self,mBlock.pivotHelper)        
            
        return        
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    

#@cgmGEN.Timer
def rig_controls(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_controls'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)
        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        ml_controlsAll = []#we'll append to this list and connect them all at the end
        mRootParent = self.mDeformNull
        mSettings = mRigNull.settings
        ml_controlsIKRO = []
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        
        b_cog = False
        if mBlock.getMessage('cogHelper'):
            b_cog = True
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
        str_ikSetup = mBlock.getEnumValueString('ikSetup')
        _b_hips_bezier_chain = BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(
            mBlock)
        ml_ikJoints = mRigNull.msgList_get('ikJoints', asMeta=True)
        
        d_controlSpaces = self.atBuilderUtils('get_controlSpaceSetupDict')
        
        # Drivers ==============================================================================================
        log.debug("|{0}| >> Attr drivers...".format(_str_func))    
        if mBlock.ikSetup:
            log.debug("|{0}| >> Build IK drivers...".format(_str_func))
            mPlug_FKIK = cgmMeta.cgmAttr(mSettings.mNode,'FKIK',attrType='float',minValue=0,maxValue=1,lock=False,keyable=True)
            
        if mBlock.reverseSetup:
            mPlug_FKReverse = cgmMeta.cgmAttr(mSettings.mNode,'FKReverse',attrType='float',minValue=0,maxValue=1,lock=False,keyable=True)
            
        
        #>> vis Drivers ====================================================================================
        
        if str_ikSetup == 'bezier':
            mPlug_visSub = self.atBuilderUtils(
                'build_visModuleMD', 'visSub', defaultValue=True)
            ATTR.set_default(mSettings.mNode, 'visSub', True)
            ATTR.set(mSettings.mNode, 'visSub', True)
        else:
            mPlug_visSub = self.atBuilderUtils('build_visModuleMD', 'visSub')
        mPlug_visDirect = self.atBuilderUtils('build_visModuleMD','visDirect')
        self.atBuilderUtils('build_visModuleProxy')#...proxyVis wiring
        
        if self.b_followParentBank:
            mPlug_followParentBankVis = cgmMeta.cgmAttr(mSettings.mNode,'visParentBank',attrType='bool', defaultValue = False,keyable = False,hidden = False)
        
        mScaleRoot = mRigNull.getMessageAsMeta('scaleRoot')
        if mScaleRoot:
            mPlug_visScaleRoot = self.atBuilderUtils('build_visModuleMD','visScaleRoot',defaultValue=False)
            mPlug_visScaleRoot.p_defaultValue = False
            #mPlug_visScaleRoot.p_value = False

        # Connect to visModule ...
        ATTR.connect(self.mPlug_visModule.p_combinedShortName, 
                     "{0}.visibility".format(self.mDeformNull.mNode))        
        
        
        if not b_cog:
            mPlug_visRoot = self.atBuilderUtils('build_visModuleMD','visRoot',defaultValue=False)
            
        """
            mPlug_visRoot = cgmMeta.cgmAttr(mSettings,'visRoot', value = True,
                                            attrType='bool', defaultValue = False,
                                            keyable = False,hidden = False)
        mPlug_visDirect = cgmMeta.cgmAttr(mSettings,'visDirect', value = True,
                                          attrType='bool', defaultValue = False,
                                          keyable = False,hidden = False)"""
        
        
        #Root ==============================================================================================
        log.debug("|{0}| >> Root...".format(_str_func))
        
        if not mRigNull.getMessage('rigRoot'):
            raise ValueError("No rigRoot found")
        
        mRoot = mRigNull.rigRoot
        log.debug("|{0}| >> Found rigRoot : {1}".format(_str_func, mRoot))
        
        
        _d = MODULECONTROL.register(mRoot,
                                    addDynParentGroup = True,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = True,
                                    **d_controlSpaces)
        
        mRoot = _d['mObj']
        mRoot.masterGroup.parent = mRootParent
        mRootParent = mRoot#Change parent going forward...
        ml_controlsAll.append(mRoot)
        
        if not b_cog:
            for mShape in mRoot.getShapes(asMeta=True):
                ATTR.connect(mPlug_visRoot.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
                
                
        #Scale Root --------------------------------------------------------------------------------------
        if mScaleRoot:            
            log.debug("|{0}| >> Scale Root...".format(_str_func))
            _d = MODULECONTROL.register(mScaleRoot,
                                        addDynParentGroup = False,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = True)
            mScaleRoot = _d['mObj']
            mRootParent = mScaleRoot#Change parent going forward...
            ml_controlsAll.append(mScaleRoot)
            
            for mShape in mScaleRoot.getShapes(asMeta=True):
                ATTR.connect(mPlug_visScaleRoot.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))            
            
                
        #FK controls =============================================================================================
        log.debug("|{0}| >> FK Controls...".format(_str_func))
        ml_fkJoints = self.mRigNull.msgList_get('controlsFK')
        
        if str_ikBase in ['hips','head']:
            p_pelvis = ml_fkJoints[0].p_position
            ml_fkJoints[1].p_parent = mRootParent
            #ml_fkJoints = ml_fkJoints[1:]
        
        ml_fkJoints[0].parent = mRootParent
        ml_controlsAll.extend(ml_fkJoints)
        
        if self.d_module['mirrorDirection'] == 'Centre':
            _fkMirrorAxis = 'translateY,translateZ,rotateY,rotateZ'
        else:
            _fkMirrorAxis = "translateX,translateY,translateZ"
    
        
        for i,mObj in enumerate(ml_fkJoints):
            d_buffer = MODULECONTROL.register(mObj,
                                              mirrorSide= self.d_module['mirrorDirection'],
                                              mirrorAxis=_fkMirrorAxis,
                                              makeAimable = True)
    
            mObj = d_buffer['mObj']
            ATTR.set_hidden(mObj.mNode,'radius',True)
            if mBlock.ikSetup:
                self.atUtils('get_switchTarget', mObj, ml_blendJoints[i])#mObj.getMessage('blendJoint'))
                
        #Reverse...---------------------------------------------------------------------------
        ml_fkReverseControls = mRigNull.msgList_get('fkReverseControls')
        if ml_fkReverseControls:
            ml_fkReverseControls[-1].parent = mRootParent
            ml_controlsAll.extend(ml_fkReverseControls)
            
            for i,mObj in enumerate(ml_fkReverseControls):
                d_buffer = MODULECONTROL.register(mObj,
                                                  mirrorSide= self.d_module['mirrorDirection'],
                                                  mirrorAxis=_fkMirrorAxis,
                                                  makeAimable = True)
        
                mObj = d_buffer['mObj']
                ATTR.set_hidden(mObj.mNode,'radius',True)
                if mBlock.ikSetup:
                    self.atUtils('get_switchTarget', mObj, mObj.getMessageAsMeta('sourceJoint').getMessage('blendJoint')[0])
        
        # Subs are doCreateAt children of their main (same frame), so both mirror alike.
        str_mirrorAxis = 'translateX,rotateY,rotateZ'

        #ControlIK ========================================================================================
        mControlIK = False
        ml_blend = mRigNull.msgList_get('blendJoints')
        ml_controlsIK = []
        
        if mRigNull.getMessage('controlIK'):
            
            mControlIK = mRigNull.controlIK
            log.debug("|{0}| >> Found controlIK : {1}".format(_str_func, mControlIK))
            
            _d = MODULECONTROL.register(mControlIK,
                                        addDynParentGroup = True,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis=str_mirrorAxis,
                                        makeAimable = True,
                                        **d_controlSpaces)
            
            mControlIK = _d['mObj']
            mControlIK.masterGroup.parent = mRootParent
            ml_controlsAll.append(mControlIK)
            
            #Register our snapToTarget -------------------------------------------------------------
            self.atUtils('get_switchTarget', mControlIK,ml_blend[self.int_handleEndIdx])
            
            ml_controlsIK.append(mControlIK)
            
            
        mControlBaseIK = False
        if mRigNull.getMessage('controlIKBase'):
            mControlBaseIK = mRigNull.controlIKBase
            log.debug("|{0}| >> Found controlBaseIK : {1}".format(_str_func, mControlBaseIK))
            
            _d = MODULECONTROL.register(mControlBaseIK,
                                        addDynParentGroup = True,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis=str_mirrorAxis,
                                        makeAimable = True,
                                        **d_controlSpaces)
                                        
            
            mControlBaseIK = _d['mObj']
            mControlBaseIK.masterGroup.parent = mRootParent
            ml_controlsAll.append(mControlBaseIK)
            ml_controlsIK.insert(0,mControlBaseIK)
            
            #Register our snapToTarget -------------------------------------------------------------
            self.atUtils('get_switchTarget', mControlBaseIK,ml_blend[0])
            
            if str_ikBase in ['hips','head'] and mBlock.scaleSetup:
                log.info("|{0}| >> Scale Pivot setup...".format(_str_func))
                TRANS.scalePivot_set(mControlBaseIK.mNode, p_pelvis)                
            

            
        #Mid controls ====================
        if self.ml_ikMidControls and not _b_hips_bezier_chain:
            log.debug("|{0}| >> Found midIKControls".format(_str_func))            
            d_mid = copy.copy(d_controlSpaces)
            if d_mid.get('addSpacePivots'):d_mid.pop('addSpacePivots')
            for i, mHandle in enumerate(self.ml_ikMidControls):
                _d = MODULECONTROL.register(mHandle,
                                            addDynParentGroup = True,
                                            mirrorSide= self.d_module['mirrorDirection'],
                                            mirrorAxis=str_mirrorAxis,
                                            makeAimable = True,
                                            **d_mid)
                
                
                mNew = _d['mObj']
                mNew.masterGroup.parent = mRootParent
                self.ml_ikMidControls[i] = mNew
                ml_controlsAll.append(mNew)            
                ml_controlsIK.insert(-1,mNew)

                if ml_blendJoints:
                    self.atUtils('get_switchTarget', mNew, DIST.get_closestTarget(mNew.mNode,[mTarget.mNode for mTarget in ml_blendJoints]))

        #Bezier IK — hips chain (any segmentType) or parent default ====================
        if _b_hips_bezier_chain:
            BEZIERIKBLOCK.rig_controls_bezier_segment_parent_hips_chain(
                self, mRigNull, ml_controlsAll, mRootParent, ml_ikJoints,
                d_controlSpaces, mPlug_visSub)
            ml_controlsIK = []
            if mControlBaseIK:
                ml_controlsIK.append(mControlBaseIK)
            if mControlIK:
                ml_controlsIK.append(mControlIK)
            ml_controlsIK = BEZIERIKBLOCK.controller_getDat_ik_merge_bezier_msglist(
                ml_controlsIK, mRigNull)
        elif (str_ikSetup == 'bezier'
              and (self.str_segmentType == 'parent'
                   or BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock))):
            if self.ml_ikMidControls:
                mRigNull.msgList_connect(
                    'controlSegMidIK',
                    [mObj.mNode for mObj in self.ml_ikMidControls])
            ml_blend = mRigNull.msgList_get('blendJoints')
            for str_chain_msg in ('bezierIKChainStart', 'bezierIKChainEnd'):
                mChainMain = mRigNull.getMessageAsMeta(str_chain_msg)
                if not mChainMain:
                    continue
                log.debug("|{0}| >> bezier chain main: {1}".format(
                    _str_func, mChainMain))
                _d = MODULECONTROL.register(
                    mChainMain,
                    addDynParentGroup=True,
                    mirrorSide=self.d_module['mirrorDirection'],
                    mirrorAxis="translateX,translateY,rotateZ",
                    makeAimable=True,
                    **d_controlSpaces)
                mChainMain = _d['mObj']
                mChainMain.masterGroup.parent = mRootParent
                ml_controlsAll.append(mChainMain)
                if ml_blend:
                    if str_chain_msg == 'bezierIKChainStart':
                        self.atUtils(
                            'get_switchTarget',
                            mChainMain,
                            ml_blend[min(self.int_segBaseIdx, len(ml_blend) - 1)])
                    else:
                        self.atUtils(
                            'get_switchTarget',
                            mChainMain,
                            ml_blend[self.int_handleEndIdx])
            ml_bezierIKSubs = mRigNull.msgList_get('bezierIKSubControls')
            if not ml_bezierIKSubs:
                ml_bezierIKSubs = self.ml_bezierIKSubControls or []
            if ml_bezierIKSubs:
                log.debug("|{0}| >> bezier IK sub controls: {1}".format(
                    _str_func, len(ml_bezierIKSubs)))
                for mSub in ml_bezierIKSubs:
                    mParentMain = mSub.getParent(asMeta=True)
                    _d = MODULECONTROL.register(
                        mSub,
                        addDynParentGroup=False,
                        mirrorSide=self.d_module['mirrorDirection'],
                        mirrorAxis=str_mirrorAxis,
                        makeAimable=False)
                    mSub = _d['mObj']
                    if mc.attributeQuery('radius', node=mSub.mNode, exists=True):
                        ATTR.set_hidden(mSub.mNode, 'radius', True)
                    if mParentMain:
                        mSub.masterGroup.p_parent = mParentMain
                    ml_controlsAll.append(mSub)

                BEZIERIKBLOCK.bezier_ik_reinit_session_meta(self)
            ml_controlsIK = BEZIERIKBLOCK.bezier_ik_rig_controls_build_controls_ik(
                mRigNull, self.md_bezierIKSubsBySlot)

            
            
        """
        mIKControlMid = mRigNull.getMessageAsMeta('controlIKMid')
        if mIKControlMid:
            log.debug("|{0}| >> Found controlIKMid : {1}".format(_str_func, mIKControlMid))
    
            _d = MODULECONTROL.register(mIKControlMid,
                                        addDynParentGroup = True,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = True,
                                        **d_controlSpaces)
            
            mIKControlMid = _d['mObj']
            mIKControlMid.masterGroup.parent = mRootParent
            ml_controlsAll.append(mIKControlMid)
            ml_controlsIKRO.append(mIKControlMid)
            
            self.atUtils('get_switchTarget', mIKControlMid,ml_blend[self.int_handleMidIdx])
            
            log.debug(cgmGEN._str_subLine)
        
        
        
        
        l_extends = ['controlEndExtendIK','controlBaseExtendIK']
        for k in l_extends:
            mControl = mRigNull.getMessageAsMeta(k)
            if mControl:
                log.debug("|{0}| >> Found : {1}".format(_str_func, k))
        
                _d = MODULECONTROL.register(mControl,
                                            addDynParentGroup = False,
                                            mirrorSide= self.d_module['mirrorDirection'],
                                            mirrorAxis="translateX,rotateY,rotateZ",
                                            makeAimable = True)
                
                mControl = _d['mObj']
                if k == 'controlEndExtendIK':
                    mControl.masterGroup.parent = mControlIK
                else:
                    mControl.masterGroup.parent = mControlBaseIK or mRoot
                    
                ml_controlsAll.append(mControl)
                ml_controlsIKRO.append(mControl)

        mControlSegMidIK = False
        #controlSegMidIK =============================================================================
        if mRigNull.getMessage('controlSegMidIK'):
            mControlSegMidIK = mRigNull.controlSegMidIK
            log.debug("|{0}| >> found controlSegMidIK: {1}".format(_str_func,mControlSegMidIK))
            
            _d = MODULECONTROL.register(mControlSegMidIK,
                                        addDynParentGroup = True, 
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = True,
                                        **d_controlSpaces)
            
            
            mControlSegMidIK = _d['mObj']
            mControlSegMidIK.masterGroup.parent = mRootParent
            ml_controlsAll.append(mControlSegMidIK)
        
            #Register our snapToTarget -------------------------------------------------------------
            self.atUtils('get_switchTarget', mControlSegMidIK, ml_blend[ MATH.get_midIndex(len(ml_blend))])"""
    
    
        if mSettings and self.str_settingsPlace != 'cog':#>> settings ==========================================
            log.debug("|{0}| >> Settings : {1}".format(_str_func, mSettings))
            
            MODULECONTROL.register(mSettings,
                                   mirrorSide= self.d_module['mirrorDirection'],
                                   )
        
            #ml_blendJoints = self.mRigNull.msgList_get('blendJoints')
            #if ml_blendJoints:
            #    mSettings.masterGroup.parent = ml_blendJoints[-1]
            #else:
            #    mSettings.masterGroup.parent = ml_fkJoints[-1]
        
        #>> handleJoints ========================================================================================
        ml_handleJoints = self.mRigNull.msgList_get('handleJoints')
        if (ml_handleJoints
                and str_ikSetup != 'bezier'
                and self.str_segmentType != 'bezier'
                and not BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock)):
            log.debug("|{0}| >> Found Handle Joints...".format(_str_func))
            
            ml_controlsAll.extend(ml_handleJoints)
            
    
            for i,mObj in enumerate(ml_handleJoints):
                d_buffer = MODULECONTROL.register(mObj,
                                                  mirrorSide= self.d_module['mirrorDirection'],
                                                  mirrorAxis="translateX,rotateY,rotateZ",
                                                  makeAimable = False)
        
                mObj = d_buffer['mObj']
                ATTR.set_hidden(mObj.mNode,'radius',True)
                
                for mShape in mObj.getShapes(asMeta=True):
                    ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))

        if (self.str_segmentType == 'bezier'
                and not BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock)):
            ml_blendJoints = mRigNull.msgList_get('blendJoints')
            ml_fkJoints = mRigNull.msgList_get('fkJoints')
            BEZIERIKBLOCK.rig_controls_bezier_segment_handles(
                self, mRigNull, ml_controlsAll, ml_blendJoints, ml_fkJoints,
                d_controlSpaces, mPlug_visSub)
            
                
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
                
                
            for a in l_order:#This order matters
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
                    if self.str_addPivot == 'ballRotate':
                        continue

                    if self.str_addPivot not in ['wobbleOnly']:
                        if self.str_addPivot == 'wobbleAdd' and a in ['spin','tilt']:
                            continue
                        for mShape in mPivot.getShapes(asMeta=True):
                            ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))                
                
        #>> Direct Controls ==================================================================================
        log.debug("|{0}| >> Direct controls...".format(_str_func))
        
        ml_rigJoints = self.mRigNull.msgList_get('rigJoints')
        ml_controlsAll.extend(ml_rigJoints)
        
        ml_segJoints_direct_parent = None
        if self.str_segmentType in ['bezier', 'ribbon', 'ribbonLive']:
            ml_segJoints_direct_parent = mRigNull.msgList_get('segmentJoints')

        for i,mObj in enumerate(ml_rigJoints):
            d_buffer = MODULECONTROL.register(mObj,
                                              typeModifier='direct',
                                              mirrorSide= self.d_module['mirrorDirection'],
                                              mirrorAxis="translateX,rotateY,rotateZ",
                                              makeAimable = False)
    
            mObj = d_buffer['mObj']
            ATTR.set_hidden(mObj.mNode,'radius',True)        
            if mObj.hasAttr('cgmIterator'):
                ATTR.set_hidden(mObj.mNode,'cgmIterator',True)

            if (ml_segJoints_direct_parent
                    and i < len(ml_segJoints_direct_parent)
                    and mObj.getMessage('masterGroup')):
                mObj.masterGroup.p_parent = ml_segJoints_direct_parent[i]
                
            for mShape in mObj.getShapes(asMeta=True):
                ATTR.connect(mPlug_visDirect.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
        
        #controlFollowParentBank -----------------------------------------------------------------------
        mControlFollowParentBank = mRigNull.getMessageAsMeta('controlFollowParentBank')
        if mControlFollowParentBank:
            log.debug("|{0}| >> controlFollowParentBank...".format(_str_func)+'-'*40)
            log.debug("|{0}| >> Found controlFollowParentBank : {1}".format(_str_func, mControlFollowParentBank))
    
            _d = MODULECONTROL.register(mControlFollowParentBank,
                                        addDynParentGroup = False,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = False)
    
            mControlFollowParentBank = _d['mObj']
            ml_controlsAll.append(mControlFollowParentBank)
    
            if self.b_followParentBank:
                for mShape in mControlFollowParentBank.getShapes(asMeta=True):
                    ATTR.connect(mPlug_followParentBankVis.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
            log.debug(cgmGEN._str_subLine)
                    
        
        #self.atBuilderUtils('check_nameMatches', ml_controlsAll)
        
        mHandleFactory = mBlock.asHandleFactory()
        for mCtrl in ml_controlsAll:
            if 'fk' in mCtrl.p_nameBase:
                ATTR.set(mCtrl.mNode,'rotateOrder',self.rotateOrder_FK)
                
            else:
                ATTR.set(mCtrl.mNode,'rotateOrder',self.rotateOrder_IK)
            
            if mCtrl.hasAttr('radius'):
                ATTR.set(mCtrl.mNode,'radius',0)        
            
            ml_pivots = mCtrl.msgList_get('spacePivots')
            if ml_pivots:
                log.debug("|{0}| >> Coloring spacePivots for: {1}".format(_str_func,mCtrl))
                for mPivot in ml_pivots:
                    mHandleFactory.color(mPivot.mNode, controlType = 'sub')        
                    ml_controlsAll.append(mPivot)
                    mPivot.constraintGroup.p_parent = self.d_module['mMasterNull'].spacePivotsGroup
    
        
        #ml_controlsAll = self.atBuilderUtils('register_mirrorIndices', ml_controlsAll)
        mRigNull.msgList_connect('controlsAll',ml_controlsAll)
        mRigNull.moduleSet.extend(ml_controlsAll)
        mRigNull.msgList_connect('controlsIK',ml_controlsIK)
        
        return 
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


#@cgmGEN.Timer
def rig_segments(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_segments'
    log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
    log.debug(self)    

    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    ml_segJoints = mRigNull.msgList_get('segmentJoints')
    mModule = self.mModule
    
    try:mRoot = mRigNull.scaleRoot
    except:mRoot = mRigNull.rigRoot

    if self.str_addPivot == 'ballRotate':
        mRoot = mRigNull.pivotResultDriver
        
    if len(ml_rigJoints)<2:
        log.debug("|{0}| >> Not enough rig joints for setup".format(_str_func))                      
        return True
    
    
    mRootParent = self.mDeformNull
    if not ml_segJoints:
        log.debug("|{0}| >> No segment joints. No segment setup necessary.".format(_str_func))
        return True
    
    ml_handleJoints = mRigNull.msgList_get('handleJoints')
    
    for mJnt in ml_segJoints:
        mJnt.drawStyle = 2
        ATTR.set(mJnt.mNode,'radius',0)
    
    if self.str_segmentType == 'parent':#len(ml_segJoints) == len(ml_handleJoints):
        for i,mJnt in enumerate(ml_segJoints):
            mJnt.p_parent = ml_handleJoints[i]
            if self.b_squashSetup:
                mJnt.segmentScaleCompensate = False

    elif self.str_segmentType == 'bezier':
        log.debug("|{0}| >> segmentType bezier (seg-joint spline)...".format(_str_func))
        mSettings = mRigNull.getMessageAsMeta('settings')
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        _d_squash_share = BLOCKSHARE.squash_stretch_ik_share_kwargs(self.d_squashStretch)
        BEZIERIKBLOCK.segment_rig_segments_bezier(
            self, mRigNull, mBlock, mModule, ml_segJoints,
            ml_handleJoints, ml_blendJoints, mRoot, mSettings,
            d_squash_share=_d_squash_share)
        log.debug("|{0}| >> segmentType bezier done".format(_str_func))
        return True

    else:
        #>> Ribbon setup ========================================================================================
        log.debug("|{0}| >> Ribbon setup...".format(_str_func))
        
        _settingsControl = mRigNull.settings.mNode
        
        _extraSquashControl = mBlock.squashExtraControl
               
        res_segScale = self.UTILS.get_blockScale(self,'segMeasure')
        mPlug_masterScale = res_segScale[0]
        mMasterCurve = res_segScale[1]
        self.fnc_connect_toRigGutsVis( mMasterCurve )

        
        _d = {'jointList':[mObj.mNode for mObj in ml_segJoints],
              'baseName':'{0}_rigRibbon'.format(self.d_module['partName']),
              'connectBy':'constraint',
              'extendEnds':mBlock.ribbonExtendEnds,#False,#True,
              #'sectionSpans':1,
              'paramaterization':mBlock.getEnumValueString('ribbonParam'),          
              'masterScalePlug':mPlug_masterScale,
              'influences':ml_handleJoints,
              'settingsControl':_settingsControl,
              'attachStartToInfluence':False,
              'attachEndToInfluence':False,#True,#for autoswim
              'parentDeformTo':mRoot,
              'squashFactorMode':self.str_squashFactorMode,
              'driverSetup':mBlock.getEnumValueString('ribbonAim'),
              'skipAim':mBlock.squashSkipAim,
              'moduleInstance':mModule}
        if getattr(self, 'str_buildEnd', None) == 'dag':
            _d['zeroTipAimFactor'] = False
        
        
        if self.str_ribbonAttachEndsToInfluence == 'both':
            _d['attachEndsToInfluences'] = True
        elif self.str_ribbonAttachEndsToInfluence == 'start':
            _d['attachStartToInfluence'] = True
        elif self.str_ribbonAttachEndsToInfluence == 'end':
            _d['attachEndToInfluence'] = True
            
        #if mBlock.getEnumValueString('ikBase') in ['hips','head']:
        #    _d['attachStartToInfluence'] = True
            
        if mBlock.special_swim:
            _d['attachStartToInfluence'] = False
            _d['attachEndToInfluence'] = False
            
            
            

        
        _d.update(BLOCKSHARE.squash_stretch_ik_share_kwargs(self.d_squashStretch))
        

        
        if self.str_segmentType in ['ribbon', 'ribbonLive']:
            _d['setupAimScale'] = (self.str_segmentStretchBy == 'scale')

            _d['liveSurface'] = self.str_segmentType == 'ribbonLive'
            #log.info(cgmGEN.logString_sub,_str_func,"segment dict...")
            #_d['sectionSpans'] = 6
            pprint.pprint(_d)
            res_ribbon = IK.ribbon(**_d)
            ml_surfaces = res_ribbon['mlSurfaces']

        elif self.str_segmentType == 'spline':
            """
            _l_segJoints = _d['jointList']
            _ml_segTmp = cgmMeta.asMeta(_l_segJoints)
            for i,mJnt in enumerate(ml_segJoints[1:]):
                mJnt.p_parent = ml_segJoints[i]
                
            mIKBaseControl = mRigNull.getMessageAsMeta('controlIKBase')
            mIKControl = mRigNull.getMessageAsMeta('controlIK')
            mSettings = mRigNull.getMessageAsMeta('settings')
            
            RIGFRAME.spline(self,_ml_segTmp, None, mIKControl, mIKBaseControl,
                            ml_handleJoints, mPlug_masterScale, 'translate',
                            mBlock.ikSplineTwistEndConnect, mBlock.ikSplineExtendEnd, mBlock.ikSplineAimEnd, mSettings)
            """
            
            
            _l_segJoints = _d['jointList']
            _ml_segTmp = cgmMeta.asMeta(_l_segJoints)
            for i,mJnt in enumerate(ml_segJoints[1:]):
                mJnt.p_parent = ml_segJoints[i]
                
            #mIKBaseControl = mRigNull.getMessageAsMeta('controlIKBase')
            #mIKControl = mRigNull.getMessageAsMeta('controlIK')
            mSettings = mRigNull.getMessageAsMeta('settings')
            

                
            mIKSplineEnd = ml_segJoints[-1].doDuplicate()
            mIKSplineEnd.rename("{}_splineEnd".format(ml_segJoints[-1].p_nameBase))
            
            ml_ikUse = copy.copy(ml_segJoints)
            ml_ikUse[-1] = mIKSplineEnd
            
            mIKSplineEnd.p_parent = ml_segJoints[-1].p_parent
            
            # ml_segJoints[-1].p_parent =  ml_handleJoints[-1]#...to get free orient
            
            pprint.pprint(ml_segJoints)
            RIGFRAME.spline(self,ml_ikUse, None, ml_handleJoints[-1], ml_handleJoints[0],
                            ml_handleJoints, mPlug_masterScale, self.str_segmentStretchBy,
                            mBlock.ikSplineTwistEndConnect, mBlock.ikSplineExtendEnd, mBlock.ikSplineAimEnd, mSettings)
            
            if mSettings.hasAttr('twistType'):
                ATTR.set_default(mSettings.mNode,'twistType',1)
                ATTR.set(mSettings.mNode,'twistType',1)
                
                
            mIKSplineEnd.dagLock()

            BEZIERIKBLOCK.segment_ik_spline_orient_follow_setup(
                ml_segJoints[-1],
                mIKSplineEnd,
                ml_handleJoints[-1],
                str_attr='followEnd',
                f_default=0.0,
                b_start=False)
            


            ATTR.set_default(mSettings.mNode,'twistType',1)
            ATTR.set(mSettings.mNode,'twistType',1)
        else:
            _l_segJoints = _d['jointList']
            _ml_segTmp = cgmMeta.asMeta(_l_segJoints)
            _d['setupAim'] = 1
            _d['setupAimScale'] = (self.str_segmentStretchBy == 'scale')
            #_d['attachEndToInfluence'] = False                
            pprint.pprint(_d)
            IK.curve(**_d)


        
        mMasterCurve.p_parent = mRoot

        #cgmGEN.func_snapShot(vars())
        ml_segJoints[0].parent = mRoot
    
        for mJnt in ml_segJoints:
            if self.b_squashSetup:
                mJnt.segmentScaleCompensate = False
            if mJnt == ml_segJoints[0]:
                continue
            print(mJnt)
            if self.str_segmentType not in ['spline']:
                mJnt.p_parent =ml_segJoints[0].p_parent
        log.debug('ribbon done')
    log.debug("done")


def rig_inflate(self):
    _str_func = 'rig_inflate'
    log.debug("|{0}| >>  ".format(_str_func) + '-' * 80)
    mBlock = self.mBlock
    mRigNull = self.mRigNull

    if not BEZIERIKBLOCK.block_squash_inflate_control(mBlock):
        return True
    if self.str_segmentType not in BEZIERIKBLOCK._SEGMENT_INFLATE_OVERLAY_SEGMENT_TYPES:
        return True

    mSettings = mRigNull.getMessageAsMeta('settings')
    ml_rigJoints = mRigNull.msgList_get('rigJoints') or []
    _str_aim_inflate = BEZIERIKBLOCK.segment_squash_stretch_aim_axis(self)
    ml_inflate_parents = BEZIERIKBLOCK.segment_inflate_direct_parent_joint_list(
        mRigNull, self.str_segmentType)
    _ikSetup = mBlock.getEnumValueString('ikSetup') if mBlock.ikSetup else None
    d_inflate_res = None

    if self.str_segmentType in BEZIERIKBLOCK._SEGMENT_INFLATE_AFTER_DEFORM_RIBBON_TYPES:
        ml_seg_joints = mRigNull.msgList_get('segmentJoints') or []
        _f_inf_min, _f_inf_max = BEZIERIKBLOCK.block_squash_inflate_factor_min_max(
            mBlock, self.d_squashStretch)
        _str_inf_mode = self.d_squashStretch.get(
            'squashInflateFactorMode',
            BEZIERIKBLOCK.block_squash_inflate_factor_mode(mBlock, 'midPeak'))
        log.info(cgmGEN.logString_msg(
            _str_func,
            'ribbon segment overlay | segJoints:{0} (leave joint squash wiring)'.format(
                len(ml_seg_joints))))
        d_inflate_res = BEZIERIKBLOCK.segment_inflate_stretch_result_from_volume_joints(
            ml_seg_joints,
            mSettings,
            _str_aim_inflate,
            '{0}_segInflate'.format(self.d_module['partName']),
            inflate_factor_min=_f_inf_min,
            inflate_factor_max=_f_inf_max,
            inflate_factor_mode=_str_inf_mode,
            inflate_factor_base_name='{0}_inflate'.format(self.d_module['partName']),
            parentGutsTo=mRigNull,
            extra_keyable=True,
            leave_joint_volume_wiring=True)
    elif self.str_segmentType == 'bezier':
        if getattr(self, 'd_segmentBezierStretch', None):
            d_inflate_res = BEZIERIKBLOCK.segment_inflate_result_from_module_volume(
                self, mBlock, mRigNull, mSettings,
                mRigNull.msgList_get('segmentJoints') or [])
    elif (_ikSetup == 'bezier'
            and self.str_segmentType == 'parent'
            and getattr(self, 'd_stretchInflateRes', None)):
        d_inflate_res = BEZIERIKBLOCK.segment_inflate_result_from_module_volume(
            self, mBlock, mRigNull, mSettings,
            mRigNull.msgList_get('ikJoints') or [])

    if (not d_inflate_res
            and self.b_scaleSetup
            and _ikSetup in ['curve', 'spline']):
        ml_ik_joints = mRigNull.msgList_get('ikJoints') or []
        _f_inf_min, _f_inf_max = BEZIERIKBLOCK.block_squash_inflate_factor_min_max(
            mBlock, self.d_squashStretch)
        _str_inf_mode = self.d_squashStretch.get(
            'squashInflateFactorMode',
            BEZIERIKBLOCK.block_squash_inflate_factor_mode(mBlock, 'midPeak'))
        res_seg_scale = self.UTILS.get_blockScale(self, 'segMeasure')
        m_plug_master_scale = res_seg_scale[0]
        m_spline_driver = getattr(self, 'mSplineDriverCurve', None)
        if (_ikSetup == 'spline'
                and m_spline_driver
                and mBlock.squashExtraControl):
            log.info(cgmGEN.logString_msg(
                _str_func,
                'spline volume squash + inflate | driver:{0}'.format(
                    m_spline_driver.p_nameShort)))
            d_inflate_res = IK.bezier_spline_stretch(
                jointList=[mObj.mNode for mObj in ml_ik_joints],
                mDriverCurve=m_spline_driver,
                mSettings=mSettings,
                aimAxis=_str_aim_inflate,
                stretchBy=self.str_segmentStretchBy,
                globalScalePlug=m_plug_master_scale.p_combinedName,
                baseName='{0}_splineVol'.format(self.d_module['partName']),
                squashStretchMain=(
                    self.d_squashStretch.get('squashStretchMain') or 'arcLength'),
                extraSquashControl=mBlock.squashExtraControl,
                extraInflateControl=True,
                squashFactorMin=mBlock.squashFactorMin,
                squashFactorMax=mBlock.squashFactorMax,
                squashFactorMode=self.str_squashFactorMode,
                inflateFactorMin=_f_inf_min,
                inflateFactorMax=_f_inf_max,
                inflateFactorMode=_str_inf_mode,
                inflateFactorBaseName='{0}_inflate'.format(self.d_module['partName']),
                parentGutsTo=mRigNull,
                inflateDriveDirectParents=True,
                volumeSquashInflateOnly=True,
                replaceExisting=True,
                useUndoChunk=False)
        elif self.b_squashSetup and ml_ik_joints:
            d_inflate_res = BEZIERIKBLOCK.segment_inflate_stretch_result_from_volume_joints(
                ml_ik_joints,
                mSettings,
                _str_aim_inflate,
                '{0}_segInflate'.format(self.d_module['partName']),
                inflate_factor_min=_f_inf_min,
                inflate_factor_max=_f_inf_max,
                inflate_factor_mode=_str_inf_mode,
                inflate_factor_base_name='{0}_inflate'.format(self.d_module['partName']),
                parentGutsTo=mRigNull,
                extra_keyable=True)

    if d_inflate_res and d_inflate_res.get('l_inflateDirectPlugs'):
        log.info(cgmGEN.logString_msg(
            _str_func,
            'inflate direct parents | ikSetup:{0} segmentType:{1} | plugs:{2}'.format(
                _ikSetup,
                self.str_segmentType,
                len(d_inflate_res.get('l_inflateDirectPlugs') or []))))
        BEZIERIKBLOCK.segment_inflate_parent_rig_direct_controls(
            mRigNull,
            d_inflate_res,
            ml_inflate_parents,
            ml_rigJoints,
            _str_aim_inflate)
    else:
        log.info(cgmGEN.logString_msg(
            _str_func,
            'skip parent wire | segmentType:{0} ikSetup:{1}'.format(
                self.str_segmentType, _ikSetup)))

    return True


#@cgmGEN.Timer
def rig_frame(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_rigFrame'.format(_short)
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        mRootParent = self.mDeformNull
        mModule = self.mModule
        ml_rigJoints = mRigNull.msgList_get('rigJoints')
        ml_fkJoints = mRigNull.msgList_get('fkJoints')
        ml_controlsFK = mRigNull.msgList_get('controlsFK')
        ml_fkUseJoints = ml_fkJoints
        ml_handleJoints = mRigNull.msgList_get('handleJoints')
        ml_baseIKDrivers = mRigNull.msgList_get('baseIKDrivers')
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        d_stretchInflate = None
        self.d_stretchInflateRes = None
        self.mSplineDriverCurve = None
        mPlug_globalScale = self.d_module['mPlug_globalScale']
        
        
        try:mRoot = mRigNull.scaleRoot
        except:mRoot = mRigNull.rigRoot
        
        mSettings = mRigNull.settings
        
        b_cog = False
        if mBlock.getMessage('cogHelper'):
            b_cog = True
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')        
        
        mIKBaseControl = mRigNull.getMessageAsMeta('controlIKBase')
        mIKControl = mRigNull.getMessageAsMeta('controlIK')
            
        mIKHandleDriver = mIKControl

        #Pivot Setup ========================================================================================
        # We need to do this here to get our pivot result which will be our new root
        if mBlock.getMessage('pivotHelper'):
            log.info("|{0}| >> Pivot setup...".format(_str_func))
            
            if self.str_addPivot == 'ballRotate':
                mPivotResultDriver = mBlock.pivotHelper.pivotBall.doCreateAt()
            else:
                mPivotResultDriver = ml_fkJoints[0].doCreateAt()

            mPivotResultDriver = ml_fkJoints[0].doCreateAt()
            _part = self.d_module['partName']
            mPivotResultDriver.addAttr('cgmName','{0}_pivotResult'.format(_part))
            mPivotResultDriver.addAttr('cgmType','driver')
            mPivotResultDriver.doName()

            
            mPivotResultDriver.addAttr('cgmAlias', '{0}_PivotResult'.format(_part))
            
            mRigNull.connectChildNode(mPivotResultDriver,'pivotResultDriver','rigNull')#Connect    
            
            cgmGEN._reloadMod(mBlock.UTILS)
            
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
                
            
            mBlock.atBlockUtils('pivots_setup', mControl = mRoot, mRigNull = mRigNull, pivotResult = mPivotResultDriver, rollSetup = 'default',
                                front = 'front', back = 'back', setup= pivotSetup, **_pivot_kws)#front, back to clear the toe, heel defaults
            mRoot = mPivotResultDriver#...set new root after pivot setup

        
        log.debug("|{0}| >> segmentScale measure...".format(_str_func))
        res_segScale = self.UTILS.get_blockScale(self,'segMeasure')
        mPlug_masterScale = res_segScale[0]
        mMasterCurve = res_segScale[1]
        mMasterCurve.p_parent = mRoot
        self.fnc_connect_toRigGutsVis( mMasterCurve )
        
        
        if mBlock.parentToDriver:
            log.debug("|{0}| >> Parent to driver".format(_str_func))
            self.mDeformNull.p_parent = self.md_dynTargetsParent['attachDriver'].mNode                
        
        #>> handleJoints =====================================================================================
        if (ml_handleJoints
                and mBlock.getEnumValueString('ikSetup') != 'bezier'
                and not BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock)
                and not BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock)):
            log.debug("|{0}| >> Handles setup...".format(_str_func))
            ml_handleParents = ml_fkJoints
            if ml_blendJoints:
                log.debug("|{0}| >> Handles parent: blend".format(_str_func))
                ml_handleParents = ml_blendJoints

            RIGFRAME.segment_handles(self, ml_handleJoints, ml_handleParents,
                                     mIKBaseControl, mRoot, str_ikBase)
           
            #if str_ikBase in ['hips','head']:
                #ml_handleJoints[0].masterGroup.p_parent = ml_handleParents[1]
            
        
        #FK Group ======================================================================================
        mFKGroup = mRoot.doCreateAt()
        mFKGroup.doStore('cgmTypeModifier','fk')
        mFKGroup.doName()
        
        mFKGroup.parent = mRoot
        mFKGroup.dagLock(True)
        
        
        #>> Build IK ======================================================================================
        if mBlock.ikSetup:
            _ikSetup = mBlock.getEnumValueString('ikSetup')
            log.debug("|{0}| >> IK Type: {1}".format(_str_func,_ikSetup))    
        
            if not mRigNull.getMessage('rigRoot'):
                raise ValueError("No rigRoot found")
            if not mRigNull.getMessage('controlIK'):
                raise ValueError("No controlIK found")            
            
            ml_ikJoints = mRigNull.msgList_get('ikJoints')
            self.ml_ikBlendUse = copy.copy(ml_ikJoints)
            self.ml_ikScaleUse = copy.copy(ml_ikJoints)
            mPlug_FKIK = cgmMeta.cgmAttr(mSettings.mNode,'FKIK',attrType='float',lock=False,keyable=True)
            _jointOrientation = self.d_orientation['str']
            
            mStart = ml_ikJoints[0]
            mEnd = ml_ikJoints[-1]
            _start = ml_ikJoints[0].mNode
            _end = ml_ikJoints[-1].mNode            
            
            #>>> Setup a vis blend result
            mPlug_FKon = cgmMeta.cgmAttr(mSettings,'result_FKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
            mPlug_IKon = cgmMeta.cgmAttr(mSettings,'result_IKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
            
            mPlug_FKonUse = mPlug_FKon
        
            NODEFACTORY.createSingleBlendNetwork(mPlug_FKIK.p_combinedName,
                                                 mPlug_IKon.p_combinedName,
                                                 mPlug_FKon.p_combinedName)
            
            #IK =====================================================================
            mIKGroup = mRoot.doCreateAt()
            mIKGroup.doStore('cgmTypeModifier','ik')
            mIKGroup.doName()
            
            mPlug_IKon.doConnectOut("{0}.visibility".format(mIKGroup.mNode))
            mPlug_FKon.doConnectOut("{0}.visibility".format(mFKGroup.mNode))
            
            mIKGroup.parent = mRoot
            mIKGroup.dagLock(True)

            if (_ikSetup == 'bezier'
                    and str_ikBase not in ['hips', 'head']):
                m_bez_ik_start, m_bez_ik_end = (
                    BEZIERIKBLOCK.segment_bezier_ik_module_start_end_controls(
                        mRigNull, self.ml_ikMidControls, mBlock))
                if m_bez_ik_start:
                    mIKBaseControl = m_bez_ik_start
                if m_bez_ik_end:
                    mIKControl = m_bez_ik_end
                    mIKHandleDriver = mIKControl
                log.info(cgmGEN.logString_msg(
                    _str_func,
                    'bezier module IK start/end | base:{0} end:{1}'.format(
                        mIKBaseControl.p_nameShort if mIKBaseControl else None,
                        mIKControl.p_nameShort if mIKControl else None)))

            if mIKControl:
                mIKControl.masterGroup.parent = mIKGroup
            if mIKBaseControl:
                mIKBaseControl.masterGroup.parent = mIKGroup
            mSplineDriverCurve = None

            if (_ikSetup == 'bezier'
                    and (self.str_segmentType == 'parent'
                         or BEZIERIKBLOCK.segment_bezier_uses_module_ik_curve(mBlock))):
                BEZIERIKBLOCK.rig_frame_bezier_ik_track_vis(
                    mRigNull, mPlug_IKon, self.ml_bezierIKTrackCurves)
            
            #mIKBaseControl = False
            mSpinGroup = False
            
            def get_spinGroup(self):
                #=========================================================================================
                log.debug("|{0}| >> spin setup...".format(_str_func))
            
                #Make a spin group
                mSpinGroup = mStart.doGroup(False,False,asMeta=True)
                mSpinGroup.doCopyNameTagsFromObject(self.mModule.mNode, ignore = ['cgmName','cgmType'])	
                mSpinGroup.addAttr('cgmName','{0}NoFlipSpin'.format(self.d_module['partName']))
                BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mSpinGroup)
                mSpinGroup.doName()
            
                mSpinGroup.parent = mRoot
            
                mSpinGroup.doGroup(True,True,typeModifier='zero')
            
                #Setup arg
                mPlug_spin = cgmMeta.cgmAttr(mIKControl,'spin',attrType='float',keyable=True, defaultValue = 0, hidden = False)
                mPlug_spin.doConnectOut("%s.r%s"%(mSpinGroup.mNode,_jointOrientation[0]))
                return mSpinGroup
                
            
            
            if mRigNull.getMessage('controlIKBase'):
                mIKBaseControl = mRigNull.controlIKBase
                
                if str_ikBase in ['hips','head']:
                    #mIKBaseControl.masterGroup.parent = mRoot
                    pass
                else:
                    #mIKBaseControl.masterGroup.parent = mIKGroup
                    
                    mBaseOrientGroup = cgmMeta.validateObjArg(mIKBaseControl.doGroup(True,False,asMeta=True,typeModifier = 'aim'),'cgmObject',setClass=True)
                    ATTR.set(mBaseOrientGroup.mNode, 'rotateOrder', _jointOrientation)
                
                    mLocBase = mIKBaseControl.doCreateAt()
                    mLocAim = mIKBaseControl.doCreateAt()
                
                    mLocAim.doStore('cgmType','aimDriver')
                    mLocBase.doStore('cgmType','baseDriver')
                
                
                    for mObj in mLocBase,mLocAim:
                        mObj.doStore('cgmName',mIKBaseControl.mNode)                        
                        mObj.doName()
                        
                                    
                    mLocAim.p_parent = mIKBaseControl.dynParentGroup
                
                    mAimTarget = mIKControl
                    """
                                        _direction = self.d_module['direction'] or 'center'
                                        if _direction.lower() == 'left':
                                            v_aim = [0,0,1]
                                        else:
                                            v_aim = [0,0,-1]"""
                
                    mc.aimConstraint(mAimTarget.mNode, mLocAim.mNode, maintainOffset = True,
                                     aimVector = [0,0,1], upVector = [0,1,0], 
                                     worldUpObject = mIKBaseControl.dynParentGroup.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)
                
                
                    mLocBase.p_parent = mIKBaseControl.dynParentGroup
                
                
                    const = mc.orientConstraint([mLocAim.mNode,mLocBase.mNode],
                                                mBaseOrientGroup.mNode, maintainOffset = True)[0]
                
                    d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mIKBaseControl.mNode,
                                                                          'aim'],
                                                                         [mIKControl.mNode,'resRootFollow'],
                                                                         [mIKControl.mNode,'resFullFollow'],
                                                                         keyable=True)
                
                    targetWeights = mc.orientConstraint(const,q=True,
                                                        weightAliasList=True,
                                                        maintainOffset=True)
                
                    #Connect                                  
                    d_blendReturn['d_result1']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[0]))
                    d_blendReturn['d_result2']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[1]))
                    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
                    d_blendReturn['d_result2']['mi_plug'].p_hidden = True                                            
                    #ATTR.set_default(mIKBaseControl.mNode, 'aim', .5)
                    #mIKBaseControl.extendIK = 0.0
                    mIKBaseControl.p_parent = mBaseOrientGroup                    
                    
                    
            else:#Spin Group
                #=========================================================================================
                log.debug("|{0}| >> spin setup...".format(_str_func))
            
                #Make a spin group
                mSpinGroup = mStart.doGroup(False,False,asMeta=True)
                mSpinGroup.doCopyNameTagsFromObject(self.mModule.mNode, ignore = ['cgmName','cgmType'])	
                mSpinGroup.addAttr('cgmName','{0}NoFlipSpin'.format(self.d_module['partName']))
                BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mSpinGroup)
                mSpinGroup.doName()
            
                mSpinGroup.parent = mRoot
            
                mSpinGroup.doGroup(True,True,typeModifier='zero')
            
                #Setup arg
                mPlug_spin = cgmMeta.cgmAttr(mIKControl,'spin',attrType='float',keyable=True, defaultValue = 0, hidden = False)
                mPlug_spin.doConnectOut("%s.r%s"%(mSpinGroup.mNode,_jointOrientation[0]))
                
                mSpinGroup.dagLock(True)

            if _ikSetup == 'rp':
                RIGFRAME.ik_rp(self,mStart,mEnd,ml_ikJoints,
                               mIKControl,mIKBaseControl,mIKHandleDriver,
                               mRoot,mIKGroup)                

            elif _ikSetup == 'bezier':
                log.debug("|{0}| >> bezier setup...".format(_str_func))

                if BEZIERIKBLOCK.segment_bezier_ik_uses_hips_chain_mains(mBlock):
                    BEZIERIKBLOCK.rig_frame_bezier_segment_hips_chain_master_groups(
                        mRigNull, mBlock)

                if self.ml_ikMidControls and mBlock.ikMidSetup:
                    BEZIERIKBLOCK.segment_bezier_module_ik_mid_setup(
                        self, mIKGroup, mIKBaseControl, mIKControl,
                        ml_ikJoints)

                for i, mJnt in enumerate(ml_ikJoints[1:]):
                    mJnt.p_parent = ml_ikJoints[i]

                mIKSplineEnd = ml_ikJoints[-1].doDuplicate()
                mIKSplineEnd.rename("{}_splineEnd".format(ml_ikJoints[-1].p_nameBase))

                ml_ikUse = copy.copy(ml_ikJoints)
                ml_ikUse[-1] = mIKSplineEnd

                mIKSplineEnd.p_parent = ml_ikJoints[-1].p_parent

                if mBlock.ikSplineParentSegEnd:
                    ml_ikJoints[-1].p_parent = mIKControl

                BEZIERIKBLOCK.bezier_ik_reinit_session_meta(self)
                ml_bezierMainIK = BEZIERIKBLOCK.bezier_ik_resolve_main_ik_list(
                    mRigNull, self.ml_ikMidControls)
                m_slot_base = mRigNull.getMessageAsMeta('bezierIKChainStart') or mIKBaseControl
                m_slot_end = mRigNull.getMessageAsMeta('bezierIKChainEnd') or mIKControl
                ml_bezierSubsPerMain = []
                for mMain in ml_bezierMainIK:
                    str_slot = BEZIERIKBLOCK.rig_shapes_bezier_main_slot_key(
                        mMain, ml_bezierMainIK, m_slot_base, m_slot_end)
                    ml_bezierSubsPerMain.append(
                        list((self.md_bezierIKSubsBySlot or {}).get(str_slot, [])))

                log.info(cgmGEN.logString_msg(
                    _str_func,
                    'bezier rig_frame | sections={0} mains={1} subs={2}'.format(
                        max(1, len(ml_bezierMainIK) - 1),
                        len(ml_bezierMainIK),
                        len(self.ml_bezierIKSubControls or []))))

                RIGFRAME.bezier(
                    self,
                    ml_ikUse,
                    mIKControl,
                    mIKBaseControl,
                    mPlug_masterScale,
                    mBlock.ikSplineTwistEndConnect,
                    mSettings=mSettings,
                    ml_bezierMainIK=ml_bezierMainIK,
                    ml_bezierSubsPerMain=ml_bezierSubsPerMain)

                if mSettings.hasAttr('twistType'):
                    ATTR.set_default(mSettings.mNode, 'twistType', 1)
                    ATTR.set(mSettings.mNode, 'twistType', 1)

                m_follow_end = BEZIERIKBLOCK.segment_ik_module_follow_end_control(
                    mRigNull, mBlock, self.ml_ikMidControls)
                if m_follow_end:
                    if getattr(self, 'str_buildEnd', None) == 'dag':
                        m_module_end = _segment_ik_module_end_for_dag_follow(
                            self, ml_ikJoints)
                        BEZIERIKBLOCK.segment_ik_end_orient_follow_setup(
                            self,
                            m_module_end,
                            m_follow_end,
                            str_attr='followIK',
                            f_default=1.0,
                            b_spline_control=False)
                    else:
                        BEZIERIKBLOCK.segment_ik_spline_orient_follow_setup(
                            ml_ikJoints[-1],
                            mIKSplineEnd,
                            m_follow_end,
                            str_attr='followIK',
                            f_default=1.0,
                            b_start=False,
                            b_spline_control=False)
                if str_ikBase == 'hips':
                    m_follow_base = (
                        BEZIERIKBLOCK.segment_ik_module_follow_base_control(
                            mRigNull))
                    if m_follow_base:
                        BEZIERIKBLOCK.segment_ik_base_orient_follow_setup(
                            self,
                            ml_ikJoints[0],
                            m_follow_base,
                            str_attr='followIK',
                            f_default=1.0,
                            b_spline_control=False)
                if BEZIERIKBLOCK._segment_bezier_should_run_spline_stretch(self, mBlock):
                    mBezierDriver = mRigNull.getMessageAsMeta('bezierIKDriverCurve')
                    _d_stretch = BEZIERIKBLOCK.segment_bezier_module_ik_spline_stretch_profile(
                        self, mBlock, self.str_segmentType, self.d_squashStretch)
                    log.info(cgmGEN.logString_msg(
                        _str_func,
                        'bezier_spline_stretch | aim:{0} stretchBy:{1} joints:{2} '
                        'segmentType:{3} measure:{4} ikVolumeSquash:{5}'.format(
                            _d_stretch['aimAxis'],
                            _d_stretch['stretchBy'],
                            len(ml_ikUse),
                            self.str_segmentType,
                            _d_stretch['squashStretchMain'],
                            _d_stretch['ikVolumeSquash'])))
                    d_stretchInflate = IK.bezier_spline_stretch(
                        jointList=[mObj.mNode for mObj in ml_ikUse],
                        mDriverCurve=mBezierDriver,
                        mSettings=mSettings,
                        aimAxis=_d_stretch['aimAxis'],
                        stretchBy=_d_stretch['stretchBy'],
                        globalScalePlug=mPlug_masterScale.p_combinedName,
                        baseName='{0}_bezier'.format(self.d_module['partName']),
                        squashStretchMain=_d_stretch['squashStretchMain'],
                        extraSquashControl=_d_stretch['extraSquashControl'],
                        extraInflateControl=False,
                        squashFactorMin=mBlock.squashFactorMin,
                        squashFactorMax=mBlock.squashFactorMax,
                        squashFactorMode=self.str_squashFactorMode,
                        parentGutsTo=mRigNull,
                        inflateDriveDirectParents=False,
                        applyVolumeSquash=_d_stretch['applyVolumeSquash'],
                        useUndoChunk=False)
                    if _d_stretch['ikVolumeSquash']:
                        self.d_stretchInflateRes = d_stretchInflate
                    if mSettings and mSettings.hasAttr('squash'):
                        ATTR.set_default(
                            mSettings.mNode, 'squash', _d_stretch['settingsSquashDefault'])
                        ATTR.set(
                            mSettings.mNode, 'squash', _d_stretch['settingsSquashDefault'])

            elif _ikSetup in ['spline','curve']:# ==============================================================================
                log.debug("|{0}| >> {1} setup...".format(_str_func,_ikSetup))
                
                ml_ribbonIkHandles = mRigNull.msgList_get('ribbonIKDrivers')
                if not ml_ribbonIkHandles:
                    raise ValueError("No ribbon IKDriversFound")
                
                ml_skinDrivers = copy.copy(ml_ribbonIkHandles)
                max_influences = 2
                
                ml_segMidDrivers = copy.copy(ml_ribbonIkHandles)
                    
                #Mid controls ====================
                if self.ml_ikMidControls and mBlock.ikMidSetup:
                    RIGFRAME.segment_mid(self,self.ml_ikMidControls,
                                         ml_segMidDrivers,mIKGroup,
                                         mIKBaseControl,mIKControl,ml_ikJoints)
                    ml_skinDrivers = [ml_skinDrivers[0]] + self.ml_ikMidControls + [ml_skinDrivers[-1]]
                    max_influences+=len(self.ml_ikMidControls)                    
                    
                

                if mIKBaseControl:
                    ml_ribbonIkHandles[0].parent = mIKBaseControl
                else:

                    ml_ribbonIkHandles[0].parent = mSpinGroup
                    
                ml_ribbonIkHandles[-1].parent = mIKControl
                
                if _ikSetup == 'spline':
                    '''
                    reload(RIGFRAME)
                    RIGFRAME.spline(self,ml_ikJoints,ml_ribbonIkHandles,mIKControl,mIKBaseControl,
                                    ml_skinDrivers,mPlug_masterScale, 'translate',
                                    mBlock.ikSplineTwistEndConnect, mBlock.ikSplineExtendEnd, mBlock.ikSplineAimEnd,
                                    mSettings)
    
                    ATTR.set_default(mSettings.mNode,'twistType',1)
                    ATTR.set(mSettings.mNode,'twistType',1)'''
                    for i,mJnt in enumerate(ml_ikJoints[1:]):
                        mJnt.p_parent = ml_ikJoints[i]

                    mIKSplineEnd = ml_ikJoints[-1].doDuplicate()
                    mIKSplineEnd.rename("{}_splineEnd".format(ml_ikJoints[-1].p_nameBase))
                    
                    ml_ikUse = copy.copy(ml_ikJoints)
                    ml_ikUse[-1] = mIKSplineEnd
                    
                    mIKSplineEnd.p_parent = ml_ikJoints[-1].p_parent
                    
                    if mBlock.ikSplineParentSegEnd:
                        ml_ikJoints[-1].p_parent = mIKControl#...to get free orient
                    
                    #pprint.pprint(ml_ikJoints)
                    _d_spline_frame = RIGFRAME.spline(self, ml_ikUse,
                                    ml_ribbonIkHandles,
                                    mIKControl,mIKBaseControl,
                                    ml_skinDrivers,
                                    mPlug_masterScale,
                                    'translate',
                                    mBlock.ikSplineTwistEndConnect,
                                    mBlock.ikSplineExtendEnd,
                                    mBlock.ikSplineAimEnd,
                                    mSettings = mSettings)
                    if _d_spline_frame:
                        mSplineDriverCurve = _d_spline_frame.get('mSplineCurve')
                        self.mSplineDriverCurve = mSplineDriverCurve
                    
                    if mSettings.hasAttr('twistType'):
                        ATTR.set_default(mSettings.mNode,'twistType',1)
                        ATTR.set(mSettings.mNode,'twistType',1)
                        
                        
                    m_follow_end = (
                        BEZIERIKBLOCK.segment_ik_module_follow_end_control(
                            mRigNull, mBlock, self.ml_ikMidControls))
                    if m_follow_end:
                        if getattr(self, 'str_buildEnd', None) == 'dag':
                            m_module_end = _segment_ik_module_end_for_dag_follow(
                                self, ml_ikJoints)
                            BEZIERIKBLOCK.segment_ik_end_orient_follow_setup(
                                self,
                                m_module_end,
                                m_follow_end,
                                str_attr='followIK',
                                f_default=0.0)
                        else:
                            BEZIERIKBLOCK.segment_ik_spline_orient_follow_setup(
                                ml_ikJoints[-1],
                                mIKSplineEnd,
                                m_follow_end,
                                str_attr='followIK',
                                f_default=0.0,
                                b_start=False)
                    if str_ikBase == 'hips':
                        m_follow_base = (
                            BEZIERIKBLOCK.segment_ik_module_follow_base_control(
                                mRigNull))
                        if m_follow_base:
                            BEZIERIKBLOCK.segment_ik_base_orient_follow_setup(
                                self,
                                ml_ikJoints[0],
                                m_follow_base,
                                str_attr='followIK',
                                f_default=0.0)
                else:
                    _d_ribbonShare = {'connectBy':'constraint',
                                      'extendEnds':True,
                                      'settingsControl':mSettings.mNode,
                                      'moduleInstance':mModule}
                    _d_ribbonShare.update(
                        BLOCKSHARE.squash_stretch_ik_share_kwargs(self.d_squashStretch))
                    
                    
                    _d = {'jointList':[mObj.mNode for mObj in ml_ikJoints],
                          'baseName' : "{0}_ikCrv".format(ml_blendJoints[0].cgmName),
                          'masterScalePlug':mPlug_masterScale,
                          'paramaterization':mBlock.getEnumValueString('ribbonParam'),                            
                          'influences':[mHandle.mNode for mHandle in ml_skinDrivers],
                          }            
                    
                    _d.update(_d_ribbonShare)
                    
                    #pprint.pprint(_d)
                    _d['parentDeformTo'] = mIKGroup
                    _d['setupAim'] = 1
                    
                    #_l_segJoints = _d['jointList']
                    #_ml_segTmp = cgmMeta.asMeta(_l_segJoints)                                    
                    IK.curve(**_d)                                    

                
                
            elif _ikSetup in ['ribbon','ribbonLive']:#===============================================================================
                log.debug("|{0}| >> ribbon setup...".format(_str_func))
                ml_ribbonIkHandles = mRigNull.msgList_get('ribbonIKDrivers')
                if not ml_ribbonIkHandles:
                    raise ValueError("No ribbon IKDriversFound")
                ml_skinDrivers = copy.copy(ml_ribbonIkHandles)
                max_influences = 2
                
                
                #log.debug("|{0}| >> segmentScale measure...".format(_str_func))
                #res_segScale = self.UTILS.get_blockScale(self,'segMeasure')
                #mPlug_masterScale = res_segScale[0]
                #mMasterCurve = res_segScale[1]
                
                ml_segMidDrivers = copy.copy(ml_ribbonIkHandles)
                    
                #Mid controls ====================
                if self.ml_ikMidControls:
                    RIGFRAME.segment_mid(self,self.ml_ikMidControls,
                                         ml_segMidDrivers,mIKGroup,
                                         mIKBaseControl,mIKControl,ml_ikJoints)
                    ml_skinDrivers = [ml_skinDrivers[0]] + self.ml_ikMidControls + [ml_skinDrivers[-1]]
                    max_influences+=len(self.ml_ikMidControls)                              
                
                    
                    
                log.debug("|{0}| >> ribbon ik handles...".format(_str_func))
                
                if mIKBaseControl:
                    ml_ribbonIkHandles[0].parent = mIKBaseControl
                else:
                    ml_ribbonIkHandles[0].parent = mSpinGroup
                    mc.aimConstraint(mIKControl.mNode,
                                     ml_ribbonIkHandles[0].mNode,
                                     maintainOffset = True, weight = 1,
                                     aimVector = self.d_orientation['vectorAim'],
                                     upVector = self.d_orientation['vectorUp'],
                                     worldUpVector = self.d_orientation['vectorOut'],
                                     worldUpObject = mSpinGroup.mNode,
                                     worldUpType = 'objectRotation' )                    
                
                ml_ribbonIkHandles[-1].parent = mIKControl
                
                
                if not  mRigNull.msgList_get('segmentJoints') and ml_handleJoints:
                    ml_skinDrivers.extend(ml_handleJoints)
                     

                d_ik = {'jointList':[mObj.mNode for mObj in ml_ikJoints],
                        'baseName' : self.d_module['partName'] + '_ikRibbon',
                        'driverSetup':mBlock.getEnumValueString('ribbonAim'),
                        'squashStretch':None,
                        'connectBy':'constraint',
                        'squashStretchMain':'arcLength',
                        'extendEnds':mBlock.ribbonExtendEnds,
                        'paramaterization':mBlock.getEnumValueString('ribbonParam'),
                        #masterScalePlug:mPlug_masterScale,
                        'settingsControl': mSettings.mNode,
                        'extraSquashControl':True,
                        'liveSurface':False if _ikSetup == 'ribbon' else True,
                        'influences':ml_skinDrivers,
                        'moduleInstance' : self.mModule}
                if getattr(self, 'str_buildEnd', None) == 'dag':
                    d_ik['zeroTipAimFactor'] = False
                
                if self.str_ribbonAttachEndsToInfluence == 'both':
                    d_ik['attachEndsToInfluences'] = True
                elif self.str_ribbonAttachEndsToInfluence == 'start':
                    d_ik['attachStartToInfluence'] = True
                elif self.str_ribbonAttachEndsToInfluence == 'end':
                    d_ik['attachEndToInfluence'] = True
                    
                
                #if str_ikBase in ['hips','head']:
                #    d_ik['attachEndsToInfluences'] = True
                    
                #if mBlock.numControls == mBlock.numJoints:
                    #d_ik['paramaterization'] = 'fixed'
                    
                
                d_ik.update(self.d_squashStretchIK)
                res_ribbon = IK.ribbon(**d_ik)
                    
                const = ml_ikJoints[-1].getConstraintsTo(asMeta=True)
                for mConst in const:
                    mConst.delete()
                mc.parentConstraint([mIKControl.mNode], ml_ikJoints[-1].mNode, maintainOffset = True)
                
                """
                #...ribbon skinCluster ---------------------------------------------------------------------
                log.debug("|{0}| >> ribbon skinCluster...".format(_str_func))

                
                
                mSkinCluster = cgmMeta.validateObjArg(mc.skinCluster ([mHandle.mNode for mHandle in ml_skinDrivers],
                                                                      mSurf.mNode,
                                                                      tsb=True,
                                                                      maximumInfluences = max_influences,
                                                                      normalizeWeights = 1,dropoffRate=10),
                                                      'cgmNode',
                                                      setClass=True)
            
                mSkinCluster.doStore('cgmName', mSurf)
                mSkinCluster.doName()    
                
                #Tighten the weights...
                #reload(CORESKIN)
                CORESKIN.surface_tightenEnds(mSurf.mNode, ml_ribbonIkHandles[0].mNode,
                                             ml_ribbonIkHandles[-1].mNode, blendLength=5)"""
                
            else:
                raise ValueError("Not implemented {0} ik setup".format(_ikSetup))

            if (self.b_squashSetup
                    and BEZIERIKBLOCK.block_squash_inflate_control(mBlock)
                    and _ikSetup == 'rp'):
                log.info(cgmGEN.logString_msg(
                    _str_func,
                    'squashInflateControl on but ikSetup=rp has no IK volume squash — inflate parent wire skipped'))
            
            
            #Parent --------------------------------------------------
            #Fk...
            
            ml_fkReverseControls = mRigNull.msgList_get('fkReverseControls')
            if ml_fkReverseControls:
                mPlug_FKReverse = cgmMeta.cgmAttr(mSettings.mNode,'FKReverse',attrType='float',minValue=0,maxValue=1,lock=False,keyable=True)
                
                mPlug_FKReverseOn = cgmMeta.cgmAttr(mSettings,'result_FKReverseOn',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
                mPlug_FKReverseOff = cgmMeta.cgmAttr(mSettings,'result_FKReversOff',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
            
                NODEFACTORY.createSingleBlendNetwork(mPlug_FKReverse.p_combinedName,
                                                     mPlug_FKReverseOn.p_combinedName,
                                                     mPlug_FKReverseOff.p_combinedName)            
                
                #Reverse FK Group ...
                mFKReverseGroup = mRoot.doCreateAt()
                mFKReverseGroup.doStore('cgmTypeModifier','fkReverse')
                mFKReverseGroup.doName()
                
                
                for arg in [
                "{}.visibility = {} * {}".format(mFKReverseGroup.mNode,mPlug_FKReverseOn.asCombinedName(), mPlug_FKon.asCombinedName()),
                "{}.visibility = {} * {}".format(mFKGroup.mNode,mPlug_FKReverseOff.asCombinedName(), mPlug_FKon.asCombinedName()),
                ]:
                    NODEFACTORY.argsToNodes(arg).doBuild()
                    
                #mPlug_FKReverseOn.doConnectOut("{0}.visibility".format(mFKReverseGroup.mNode))
                #mPlug_FKReverseOff.doConnectOut("{0}.visibility".format(mFKGroup.mNode))
                
                mFKReverseGroup.parent = mRoot
                mFKReverseGroup.dagLock(True)
                ml_fkReverseControls[-1].masterGroup.parent = mFKReverseGroup
                
                
                #mFKGroup = mRoot.doCreateAt()
                #mFKGroup.doStore('cgmTypeModifier','fk')
                #mFKGroup.doName()                
                #mFKReverseGroup.parent = mRoot
                
                mPlug_FKonUse = mPlug_FKReverseOff
                
                
                ml_fkBlendJoints  = mRigNull.msgList_get('fkBlendJoints')
                ml_fkBlendJoints[0].parent = mRoot
                ml_fkUseJoints = ml_fkBlendJoints
            
            
            
            if str_ikBase in ['hips','head']:
                ml_controlsFK[0].masterGroup.p_parent = mFKGroup
                ml_controlsFK[1].masterGroup.p_parent = mFKGroup
                
                #mPlug_FKonUse.doConnectOut("{0}.visibility".format(ml_fkJoints[1].masterGroup.mNode))
            else:
                #mPlug_FKonUse.doConnectOut("{0}.visibility".format(ml_fkJoints[0].masterGroup.mNode))
                ml_controlsFK[0].masterGroup.p_parent = mFKGroup
                
                
            
                
                
            
            
            ml_blendJoints[0].parent = mRoot
            if _ikSetup in ['spline', 'bezier']:
                ml_ikJoints[0].parent = mIKBaseControl.masterGroup.p_parent
            else:
                ml_ikJoints[0].parent = mIKBaseControl
            
            ml_fkAttachJoints = []
            for mObj in ml_fkUseJoints:
                mAttach = mObj.getMessageAsMeta('fkAttach')
                ml_fkAttachJoints.append(mAttach or mObj)
                
            #Setup our reverse fk blend setup....
            if ml_fkReverseControls:
                ml_fkReverseDrivers = mRigNull.msgList_get('fkReverseDrivers')
                
                RIGCONSTRAINT.blendChainsBy(ml_fkJoints,ml_fkReverseDrivers,ml_fkBlendJoints,
                                            driver = mPlug_FKReverse.p_combinedName,
                                            l_constraints=['parent','scale'])                
                
            

            #Setup blend ----------------------------------------------------------------------------------
            if self.b_scaleSetup and _ikSetup in [
                    'ribbon', 'ribbonLive', 'curve', 'bezier', 'spline']:
                log.debug("|{0}| >> scale blend chain setup...".format(_str_func))
                RIGCONSTRAINT.blendChainsBy(
                    ml_fkAttachJoints, self.ml_ikBlendUse, ml_blendJoints,
                    driver=mPlug_FKIK.p_combinedName,
                    l_constraints=['parent'])
                RIGCONSTRAINT.blendChainsScaleByAttr(
                    ml_fkAttachJoints, self.ml_ikScaleUse, ml_blendJoints,
                    driver=mPlug_FKIK.p_combinedName)

                # Ribbon / spline driver scale on IK — not bezier (stretch owns IK channels).
                if _ikSetup in ['ribbon', 'ribbonLive', 'curve']:
                    if _ikSetup not in ['curve']:
                        ml_ikScaleTargets = [mIKControl]

                        if mIKBaseControl:
                            mc.scaleConstraint(
                                mIKBaseControl.mNode, ml_ikJoints[0].mNode,
                                maintainOffset=True)
                            ml_ikScaleTargets.append(mIKBaseControl)
                        else:
                            mc.scaleConstraint(
                                mRoot.mNode, ml_ikJoints[0].mNode,
                                maintainOffset=True)
                            ml_ikScaleTargets.append(mRoot)

                        mc.scaleConstraint(
                            mIKControl.mNode, ml_ikJoints[-1].mNode,
                            maintainOffset=True)

                        _targets = [mHandle.mNode for mHandle in ml_ikScaleTargets]

                        for mJnt in ml_ikJoints[1:-1]:
                            _vList = DIST.get_normalizedWeightsByDistance(
                                mJnt.mNode, _targets)
                            _scale = mc.scaleConstraint(
                                _targets, mJnt.mNode, maintainOffset=True)
                            CONSTRAINT.set_weightsByDistance(_scale[0], _vList)

                    for mJnt in ml_ikJoints[1:]:
                        mJnt.p_parent = mIKGroup
                        if not self.b_squashSetup:
                            mJnt.segmentScaleCompensate = False

                for mJnt in ml_blendJoints:
                    if not self.b_squashSetup:
                        mJnt.segmentScaleCompensate = False
                    if mJnt == ml_blendJoints[0]:
                        continue
                    mJnt.p_parent = ml_blendJoints[0].p_parent

            else:
                RIGCONSTRAINT.blendChainsBy(
                    ml_fkAttachJoints, self.ml_ikBlendUse, ml_blendJoints,
                    driver=mPlug_FKIK.p_combinedName,
                    l_constraints=['parent'])
        

        #cgmGEN.func_snapShot(vars())
        return    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


@cgmGEN.Timer
def rig_followParentBankSetup(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_followParentBankSetup'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    if not self.b_followParentBank:
        log.debug("|{0}| >> No follow parent bank setup...".format(_str_func))
        return True
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mModule = self.mModule
    
    if not mRigNull.getMessage('rigRoot'):
        raise ValueError("No rigRoot found for follow parent bank")
    mBankRoot = mRigNull.rigRoot
    
    log.debug("|{0}| >> followParentBank setup ...".format(_str_func)+'-'*40)
    ml_followParentBankJoints = mRigNull.msgList_get('followParentBankJoints')
    mControlFollowParentBank = mRigNull.getMessageAsMeta('controlFollowParentBank')
    if not mControlFollowParentBank:
        raise ValueError("No controlFollowParentBank found for follow parent bank setup")
    
    ml_followParentBankJoints[0].p_parent = mBankRoot
    
    mParentRigNull = self.d_module['mModuleParent'].rigNull
    mParentDriver = None
    for plug in ['controlIK','pivotResultDriver','handle']:
        mParentDriver = mParentRigNull.getMessageAsMeta(plug)
        if mParentDriver:
            log.debug("|{0}| >> followParentBank parent: {1}".format(_str_func,mParentDriver)+'-'*40)
            break
        
    if not mParentDriver:
        raise Exception("No parent driver found for follow parent bank")
    
    mControlFollowParentBank.masterGroup.parent = mParentDriver
    
    mIKControlTarget = ml_followParentBankJoints[-1]
    ml_fkAimJoints = ml_followParentBankJoints
    
    ml_chain1 = ml_followParentBankJoints[:-1]
    mChain2Base = ml_followParentBankJoints[-2].doDuplicate(po=True)
    mChain2Base.p_parent = ml_followParentBankJoints[-2]
    
    ml_followParentBankJoints[-1].p_parent = mChain2Base
    ml_chain2 = [mChain2Base, ml_followParentBankJoints[-1]]
    
    mFKAim_base = ml_followParentBankJoints[0].doDuplicate(po=True)
    mFKAim_end = ml_followParentBankJoints[-1].doDuplicate(po=True)
    ml_fkAimJoints = [mFKAim_base, mFKAim_end]
    mFKAim_end.p_parent = mFKAim_base
    
    mFKAim_base.p_parent = mBankRoot
    
    JOINT.orientChain(ml_fkAimJoints,
                      worldUpAxis=self.mVec_up)
    
    for i,mJnt in enumerate(ml_fkAimJoints):
        mJnt.rename('{0}_bank_fkDriver_{1}'.format(self.d_module['partName'],i))
    
    d_chains = {'start':{'start':ml_chain1[0],
                         'end':ml_chain1[-1],
                         'baseName':self.d_module['partName'] + 'followParentBankIK1',},
                'end':{'start':ml_chain2[0],
                       'end':ml_chain2[-1],
                       'baseName':self.d_module['partName'] + 'followParentBankIK2'}}
    for t in ['start','end']:
        d_return = IK.handle(d_chains[t]['start'].mNode,
                             d_chains[t]['end'].mNode,
                             solverType='ikSCsolver',
                             baseName=d_chains[t]['baseName'],
                             moduleInstance=mModule)
    
        mIKHandle = d_return['mHandle']
        mIKHandle.parent = mControlFollowParentBank
    
    mIKControlTarget = ml_chain2[0]
    
    log.debug("|{0}| >> pivotBank | ik connection setup ...".format(_str_func)+'-'*40)
    
    def create_digitParentBlendDag(mBankDriver,
                                   plugToRigNull,
                                   alias,
                                   mRoot,
                                   mParentSettings,
                                   attrOne,
                                   attrTwo):
    
        mBase = mBankDriver.doDuplicate(po=True)
        mBlend = mBankDriver.doDuplicate(po=True)
        
        for mDag in mBase,mBlend:
            mDag.p_parent = mRoot
            
        
        _constraint = mc.parentConstraint([mBase.mNode,mBankDriver.mNode],
                                          mBlend.mNode,
                                          maintainOffset=True)[0]
        
        targetWeights = mc.parentConstraint(_constraint,q=True,
                                            weightAliasList=True,
                                            maintainOffset=True)
        
        _parentsettings = mParentSettings.mNode
        ATTR.connect("{0}.{1}".format(_parentsettings,attrOne),
                     "{0}.{1}".format(_constraint,targetWeights[0]))
        ATTR.connect("{0}.{1}".format(_parentsettings,attrTwo),
                     "{0}.{1}".format(_constraint,targetWeights[1]))
        
        mBlend.doStore('cgmAlias', alias)
        mRigNull.connectChildNode(mBlend,plugToRigNull,'rigNull')
        
        return mBlend
    
    mParentSettings = self.d_module['mModuleParent'].rigNull.settings
    
    if mParentSettings.hasAttr('result_IKon'):
        create_digitParentBlendDag(mIKControlTarget,'bankParentIKDriver',
                                   'followParentBank',mBankRoot,mParentSettings,
                                   'result_FKon','result_IKon')
    
    if mParentSettings.hasAttr('result_FKon'):
        log.debug("|{0}| >> pivotBank | fk connection setup ...".format(_str_func)+'-'*40)
        create_digitParentBlendDag(ml_fkAimJoints[0],'bankParentFKDriver',
                                   'followParentBank',mBankRoot,mParentSettings,
                                   'result_FKon','result_IKon')
    
    mc.aimConstraint(mControlFollowParentBank.mNode, ml_fkAimJoints[0].mNode, maintainOffset = True,
                     aimVector = [0,0,1], upVector = [0,1,0],
                     worldUpObject = mBankRoot.mNode,
                     worldUpType = 'objectrotation',
                     worldUpVector = [0,1,0])
    
    return True


##@cgmGEN.Timer
def rig_matchSetup(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_matchSetup'.format(_short)
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        mRootParent = self.mDeformNull
        mControlIK = mRigNull.controlIK
        mSettings = mRigNull.settings
        
        ml_rigJoints = mRigNull.msgList_get('rigJoints')
        ml_fkJoints = mRigNull.msgList_get('fkJoints')
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        ml_ikJoints = mRigNull.msgList_get('ikJoints')
        
        if not ml_ikJoints:
            return log.warning("|{0}| >> No Ik joints. Can't setup match".format(_str_func))
        
        len_fk = len(ml_fkJoints)
        len_ik = len(ml_ikJoints)
        len_blend = len(ml_blendJoints)
        
        if len_blend != len_ik and len_blend != len_fk:
            raise ValueError("|{0}| >> All chains must equal length. fk:{1} | ik:{2} | blend:{2}".format(_str_func,len_fk,len_ik,len_blend))
        
        cgmGEN.func_snapShot(vars())
        
        mDynSwitch = mBlock.atRigModule('get_dynSwitch')
        _jointOrientation = self.d_orientation['str']
        
        
        
        #>>> FK to IK ==================================================================
        log.debug("|{0}| >> fk to ik...".format(_str_func))
        mMatch_FKtoIK = cgmRIGMETA.cgmDynamicMatch(dynObject=mControlIK,
                                                   dynPrefix = "FKtoIK",
                                                   dynMatchTargets = ml_blendJoints[-1])
        mMatch_FKtoIK.addPrematchData({'spin':0})
        
        
        
        
        
        #>>> IK to FK ==================================================================
        log.debug("|{0}| >> ik to fk...".format(_str_func))
        ml_fkMatchers = []
        for i,mObj in enumerate(ml_fkJoints):
            mMatcher = cgmRIGMETA.cgmDynamicMatch(dynObject=mObj,
                                                 dynPrefix = "IKtoFK",
                                                 dynMatchTargets = ml_blendJoints[i])        
            ml_fkMatchers.append(mMatcher)
            
        #>>> IK to FK ==================================================================
        log.debug("|{0}| >> Registration...".format(_str_func))
        
        mDynSwitch.addSwitch('snapToFK',"{0}.FKIK".format(mSettings.mNode),#[mSettings.mNode,'FKIK'],
                             0,
                             ml_fkMatchers)
        
        mDynSwitch.addSwitch('snapToIK',"{0}.FKIK".format(mSettings.mNode),#[mSettings.mNode,'FKIK'],
                             1,
                             [mMatch_FKtoIK])        
        
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
def rig_cleanUp(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_cleanUp'
        log.debug("|{0}| >>  ".format(_str_func)+ '-'*80)
        log.debug(self)
        
         
    
        mRigNull = self.mRigNull
        mSettings = mRigNull.settings
        
        mRoot = mRigNull.rigRoot
        mScaleRoot = mRigNull.getMessageAsMeta('scaleRoot')
        
        mBlock = self.mBlock
        b_ikOrientToWorld = mBlock.ikOrientToWorld
        
        mRootParent = self.mDeformNull
        mMasterControl= self.d_module['mMasterControl']
        mMasterDeformGroup= self.d_module['mMasterDeformGroup']    
        mMasterNull = self.d_module['mMasterNull']
        mModuleParent = self.d_module['mModuleParent']
        mPlug_globalScale = self.d_module['mPlug_globalScale']
        
        #if not self.mConstrainNull.hasAttr('cgmAlias'):
            #self.mConstrainNull.addAttr('cgmAlias','{0}_rootNull'.format(self.d_module['partName']))
        
        mAttachDriver = self.md_dynTargetsParent['attachDriver']
        if mAttachDriver and not mAttachDriver.hasAttr('cgmAlias'):
            mAttachDriver.addAttr('cgmAlias','{0}_rootDriver'.format(self.d_module['partName']))    
        
        #>>  DynParentGroups - Register parents for various controls ============================================
        ml_baseDynParents = []
        ml_endDynParents = self.ml_dynParentsAbove + self.ml_dynEndParents# + [mRoot]
        ml_ikDynParents = []
        
        """
        ml_baseDynParents = []
        ml_endDynParents = [mRoot,mMasterNull.puppetSpaceObjectsGroup, mMasterNull.worldSpaceObjectsGroup]
        
        if mModuleParent:
            mi_parentRigNull = mModuleParent.rigNull
            if mi_parentRigNull.getMessage('rigRoot'):
                ml_baseDynParents.append( mi_parentRigNull.rigRoot )        
            if mi_parentRigNull.getMessage('controlIK'):
                ml_baseDynParents.append( mi_parentRigNull.controlIK )	    
            if mi_parentRigNull.getMessage('controlIKBase'):
                ml_baseDynParents.append( mi_parentRigNull.controlIKBase )
            ml_parentRigJoints =  mi_parentRigNull.msgList_get('rigJoints')
            if ml_parentRigJoints:
                ml_used = []
                for mJnt in ml_parentRigJoints:
                    if mJnt in ml_used:continue
                    if mJnt in [ml_parentRigJoints[0],ml_parentRigJoints[-1]]:
                        ml_baseDynParents.append( mJnt.masterGroup)
                        ml_used.append(mJnt)"""
                        
                        
        #...Root controls ========================================================================================
        log.debug("|{0}| >>  Root: {1}".format(_str_func,mRoot))
        
        if b_ikOrientToWorld:BUILDUTILS.control_convertToWorldIK(mRoot)
        
        ml_targetDynParents = [self.md_dynTargetsParent['attachDriver']]
            
        if not mRoot.hasAttr('cgmAlias'):
            mRoot.addAttr('cgmAlias','{0}_root'.format(self.d_module['partName']))
        
        
        #if mBlock.root_dynParentScaleMode == 2:
        ml_targetDynParents.extend(self.ml_dynParentsAbove)        
        
        ml_targetDynParents.extend(self.ml_dynEndParents)
        if self.b_followParentBank:
            mParentBankFK = mRigNull.getMessageAsMeta('bankParentFKDriver')
            if mParentBankFK:
                ml_targetDynParents.insert(0, mParentBankFK)
        mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mRoot.mNode,dynMode=0)
        ml_targetDynParents.extend(mRoot.msgList_get('spacePivots',asMeta = True))
    
        if self.b_scaleSetup or self.b_followParentBank:
            ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
    
        log.debug("|{0}| >>  Root Targets...".format(_str_func,mRoot))
        #pprint.pprint(ml_targetDynParents)
        
        for mTar in ml_targetDynParents:
            mDynGroup.addDynParent(mTar)
        
        mDynGroup.dynMode = mBlock.root_dynParentMode
        mDynGroup.scaleMode = mBlock.root_dynParentScaleMode
            
        mDynGroup.rebuild()
        #mDynGroup.dynFollow.p_parent = self.mConstrainNull
        
        if self.b_scaleSetup:
            # Root defaults to its own attachDriver, not the attachPoint driver.
            BUILDUTILS.scaleSetup_dynParentDefaultIndex(
                self, mRoot, mDynGroup, mBlock=mBlock, mTarget=mAttachDriver)
            # scaleSpace (only exists when root_dynParentScaleMode is space): parent cog when there is one.
            # parentToDriver asks for the driver's scale, so it stays on the attachDriver.
            mScaleTarget = mAttachDriver
            if not mBlock.parentToDriver:
                mScaleTarget = self.md_dynTargetsParent.get('cog') or mAttachDriver
            BUILDUTILS.scaleSetup_dynParentDefaultIndex(
                self, mRoot, mDynGroup, mBlock=mBlock, mTarget=mScaleTarget, attrs=['scaleSpace'])
            for _a in ['space', 'orientTo', 'follow', 'scaleSpace']:
                if mRoot.hasAttr(_a):
                    log.info("|{0}| >> Root default | {1}: {2}".format(
                        _str_func, _a, ATTR.get_enumValueString(mRoot.mNode, _a)))
        
        ml_endDynParents.insert(0, mRoot)
        if self.b_scaleSetup:
            ml_baseDynParents.append(mRoot)
        
        if mScaleRoot:
            mScaleRoot.addAttr('cgmAlias','{0}_scaleRoot'.format(self.d_module['partName']))            
            ml_baseDynParents.insert(0,mScaleRoot)

        mPivotResultDriver = mRigNull.getMessageAsMeta('pivotResultDriver')
        
        
        #...ik controls ==================================================================================
        log.debug("|{0}| >>  IK Handles ... ".format(_str_func))                
        
        ml_ikControls = []
        mControlIK = mRigNull.getMessageAsMeta('controlIK')
        mControlIKBase = mRigNull.getMessageAsMeta('controlIKBase')
        str_ikSetup = mBlock.getEnumValueString('ikSetup')
        str_ikBase = mBlock.getEnumValueString('ikBase')

        if (str_ikSetup == 'bezier'
                and str_ikBase not in ['hips', 'head']):
            m_bez_ik_start, m_bez_ik_end = (
                BEZIERIKBLOCK.segment_bezier_ik_module_start_end_controls(
                    mRigNull, getattr(self, 'ml_ikMidControls', None), mBlock))
            if m_bez_ik_start:
                ml_ikControls.append(m_bez_ik_start)
            if m_bez_ik_end and m_bez_ik_end not in ml_ikControls:
                ml_ikControls.append(m_bez_ik_end)
        else:
            if mControlIK:
                ml_ikControls.append(mControlIK)
            if mControlIKBase:
                ml_ikControls.append(mControlIKBase)

        m_base_ik = mControlIKBase
        if (str_ikSetup == 'bezier'
                and str_ikBase not in ['hips', 'head']):
            m_bez_ik_start, _m_bez_ik_end = (
                BEZIERIKBLOCK.segment_bezier_ik_module_start_end_controls(
                    mRigNull, getattr(self, 'ml_ikMidControls', None), mBlock))
            if m_bez_ik_start:
                m_base_ik = m_bez_ik_start

        for mHandle in ml_ikControls:
            log.debug("|{0}| >>  IK Handle: {1}".format(_str_func,mHandle))
            
            
            if b_ikOrientToWorld:
                if m_base_ik and mHandle.mNode == m_base_ik.mNode and str_ikBase not in ['hips','head']:
                    pass
                else:
                    BUILDUTILS.control_convertToWorldIK(mHandle)
            
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mHandle,dynMode=0)
            if m_base_ik and mHandle.mNode == m_base_ik.mNode:
                if mBlock.hasAttr('ikBaseDynParentMode'):
                    mDynGroup.dynMode = mBlock.ikBaseDynParentMode
                else:
                    mDynGroup.dynMode = mBlock.ikDynParentMode
            else:
                mDynGroup.dynMode = mBlock.ikDynParentMode
            
            
            ml_targetDynParents = ml_baseDynParents + [self.md_dynTargetsParent['attachDriver']] + ml_endDynParents
            
            ml_targetDynParents.append(self.md_dynTargetsParent['world'])
            ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
            
            if mPivotResultDriver:
                ml_targetDynParents.insert(0, mPivotResultDriver)
            
            if self.b_followParentBank:
                if mControlIK and mHandle in [mControlIK, mControlIKBase]:
                    mParentBank = mRigNull.getMessageAsMeta('bankParentIKDriver')
                    if mParentBank:
                        log.debug("|{0}| >>  found parent bank IK: {1}".format(_str_func,mHandle))
                        ml_targetDynParents.insert(0,mParentBank)
        
            if self.b_scaleSetup or self.b_followParentBank:
                ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
        
            #if mModuleParent:
            #    mDynGroup.dynMode = 2
        
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
                
            mDynGroup.rebuild()
            
            #mDynGroup.dynFollow.p_parent = self.mConstrainNull
            if mDynGroup.getMessage('dynFollow'):
                mDynGroup.dynFollow.p_parent = self.mConstrainNull
                

                
        log.debug("|{0}| >>  IK targets...".format(_str_func))
        #pprint.pprint(ml_targetDynParents)        
        log.debug(cgmGEN._str_subLine)
                  
                  
        #Mid controls ====================
        if self.ml_ikMidControls:
            log.debug("|{0}| >> Found midIKControls".format(_str_func))       
            for mHandle in self.ml_ikMidControls:
                #if b_ikOrientToWorld:BUILDUTILS.control_convertToWorldIK(mHandle)
            
                #mParent = mHandle.masterGroup.getParent(asMeta=True)
                ml_targetDynParents = []
                mMainDriver = mHandle.getMessageAsMeta('mainDriver')
                if mMainDriver:
                    ml_targetDynParents.append(mMainDriver)
                    mMainDriver.doStore('cgmAlias','midIKBase')
                else:
                    pass
                    #if not mParent.hasAttr('cgmAlias'):
                    #    mParent.doStore('cgmAlias','midIKBase')
                
                mPivotResultDriverMid = mRigNull.getMessageAsMeta('pivotResultDriver')
                    
                ml_targetDynParents.extend([mPivotResultDriverMid] + ml_ikControls)
                
                ml_targetDynParents.extend(ml_baseDynParents + ml_endDynParents)
                #ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
                
                mMainDriver = mHandle.getMessageAsMeta('mainDriver')
                if mMainDriver:
                    ml_targetDynParents.insert(0,mMainDriver)
                
                if self.b_scaleSetup:
                    ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
                
                mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mHandle,dynMode=0)
                
                mDynGroup.dynMode = mBlock.ikMidDynParentMode
                mDynGroup.scaleMode = mBlock.ikMidDynScaleMode                
            
                for mTar in ml_targetDynParents:
                    mDynGroup.addDynParent(mTar)
                mDynGroup.rebuild()
                #mDynGroup.dynFollow.p_parent = self.mConstrainNull
                
                log.debug("|{0}| >>  IK Mid targets...".format(_str_func,mRoot))
                #pprint.pprint(ml_targetDynParents)                
                log.debug(cgmGEN._str_subLine)   
                
                self.fnc_connect_toRigGutsVis( [mMainDriver] )        
                
                
        """
        if mRigNull.getMessage('controlSegMidIK'):
            log.debug("|{0}| >>  IK Mid Handle ... ".format(_str_func))                
            mHandle = mRigNull.controlSegMidIK
            if b_ikOrientToWorld:BUILDUTILS.control_convertToWorldIK(mHandle)
            
            mParent = mHandle.masterGroup.getParent(asMeta=True)
            ml_targetDynParents = []
            mMainDriver = mHandle.getMessageAsMeta('mainDriver')
            if mMainDriver:
                ml_targetDynParents.append(mMainDriver)
                mMainDriver.doStore('cgmAlias','midIKBase')
            else:
                if not mParent.hasAttr('cgmAlias'):
                    mParent.doStore('cgmAlias','midIKBase')
            
            mPivotResultDriver = mRigNull.getMessage('pivotResultDriver',asMeta=True)
            if mPivotResultDriver:
                mPivotResultDriver = mPivotResultDriver[0]
            ml_targetDynParents.extend([mPivotResultDriver,mControlIK,mParent])
            
            ml_targetDynParents.extend(ml_baseDynParents + ml_endDynParents)
            #ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
            
            mMainDriver = mHandle.getMessageAsMeta('mainDriver')
            if mMainDriver:
                ml_targetDynParents.insert(0,mMainDriver)
            
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mHandle,dynMode=0)
            #mDynGroup.dynMode = 2
        
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
            mDynGroup.rebuild()
            #mDynGroup.dynFollow.p_parent = self.mConstrainNull
            
            log.debug("|{0}| >>  IK Mid targets...".format(_str_func,mRoot))
            #pprint.pprint(ml_targetDynParents)                
            log.debug(cgmGEN._str_subLine)    """

        #...rigjoints ============================================================================================
        if mBlock.spaceSwitch_direct:
            log.debug("|{0}| >>  Direct...".format(_str_func))                
            for i,mObj in enumerate(mRigNull.msgList_get('rigJoints')):
                log.debug("|{0}| >>  Direct: {1}".format(_str_func,mObj))                        
                ml_targetDynParents = copy.copy(ml_baseDynParents)
                ml_targetDynParents.extend(mObj.msgList_get('spacePivots',asMeta=True) or [])
                
                mParent = mObj.masterGroup.getParent(asMeta=True)
                if not mParent.hasAttr('cgmAlias'):
                    mParent.addAttr('cgmAlias','{0}_rig{1}_base'.format(mObj.cgmName,i))
                ml_targetDynParents.insert(0,mParent)
                ml_targetDynParents.extend(ml_endDynParents)
                
                mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mObj.mNode,dynMode=0)
                #mDynGroup.dynMode = 2
                for mTar in ml_targetDynParents:
                    mDynGroup.addDynParent(mTar)
                mDynGroup.rebuild()
                
                #mDynGroup.dynFollow.p_parent = mRoot
        
        #...fk controls ====================================================================================
        log.debug("|{0}| >>  FK...".format(_str_func)+'-'*80)                
        ml_fkJoints = self.mRigNull.msgList_get('controlsFK')
        
        ml_fkJoints = self.mRigNull.msgList_get('fkJoints')
        ml_fkReverseControls = self.mRigNull.msgList_get('fkReverseControls')
        if ml_fkReverseControls:
            ml_fkReverseControls.reverse()
        
        for ml in [ml_fkJoints, ml_fkReverseControls]:
            for i,mObj in enumerate(ml):
                if i and not mBlock.spaceSwitch_fk:
                    continue
                if not mObj.getMessage('masterGroup'):
                    log.debug("|{0}| >>  Lacks masterGroup: {1}".format(_str_func,mObj))            
                    continue
                log.debug("|{0}| >>  FK: {1}".format(_str_func,mObj))
                ml_targetDynParents = copy.copy(ml_baseDynParents)
                ml_targetDynParents.append(self.md_dynTargetsParent['attachDriver'])
                
                mParent = mObj.masterGroup.getParent(asMeta=True)
                if not mParent.hasAttr('cgmAlias'):
                    mParent.addAttr('cgmAlias','{0}_base'.format(mObj.p_nameBase))
                    
                if i == 0:
                    ml_targetDynParents.append(mParent)
                    _mode = 2
                    
                    if mPivotResultDriver:
                        ml_targetDynParents.insert(0, mPivotResultDriver)
                    
                    if self.b_followParentBank:
                        mParentBank = mRigNull.getMessageAsMeta('bankParentFKDriver')
                        if mParentBank:
                            ml_targetDynParents.insert(0,mParentBank)
                else:
                    ml_targetDynParents.insert(0,mParent)
                    _mode = 2
                
                ml_targetDynParents.extend(ml_endDynParents)
                ml_targetDynParents.extend(mObj.msgList_get('spacePivots',asMeta = True))
                
                if self.b_scaleSetup or self.b_followParentBank:
                    ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
            
            
                mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mObj.mNode, dynMode=_mode)# dynParents=ml_targetDynParents)
                #mDynGroup.dynMode = 2
            
                for mTar in ml_targetDynParents:
                    mDynGroup.addDynParent(mTar)
                mDynGroup.rebuild()
        
                if i == 0:
                    mDynGroup.dynFollow.p_parent = mRoot    
                
                log.debug("|{0}| >>  FK targets: {1}...".format(_str_func,mObj))
                #pprint.pprint(ml_targetDynParents)                
                log.debug(cgmGEN._str_subLine)    
        
        
        
        #Settings =================================================================================
        log.debug("|{0}| >> Settings...".format(_str_func))
        mSettings.visRoot = 0
        mSettings.visDirect = 0
        if str_ikSetup == 'bezier':
            ATTR.set_default(mSettings.mNode, 'visSub', True)
            mSettings.visSub = True
        
        
        ml_handleJoints = mRigNull.msgList_get('handleJoints')
        if str_ikSetup == 'bezier' and ml_handleJoints:
            log.debug("|{0}| >> hide handle joints".format(_str_func))
            for mHandle in ml_handleJoints:
                mHandle.drawStyle = 2
                ATTR.set(mHandle.mNode, 'radius', 0)
        """
        if ml_handleJoints:
            #ATTR.set_default(ml_handleJoints[-1].mNode, 'followRoot', 1.0)
            #ml_handleJoints[-1].followRoot = 1.0
            for mHandle in ml_handleJoints:
                ATTR.set_default(mHandle.mNode, 'followRoot', 1.0)
                mHandle.followRoot = 1.0
                
            if mBlock.getEnumValueString('ikBase') not in ['hips','head']:
                ATTR.set_default(ml_handleJoints[0].mNode, 'followRoot', 0.0)
                ml_handleJoints[0].followRoot = 0.0"""
                

        """
        if mSettings.hasAttr('FKIK'):
            if mBlock.blockType in ['tail']:
                _v = 0.0
            else:
                _v = 1.0
            ATTR.set_default(mSettings.mNode, 'FKIK', _v)
            mSettings.FKIK = _v
        """
        
        #Lock and hide =================================================================================
        ml_blendJoints = mRigNull.msgList_get('blendJoints',asMeta=True)
        for mJnt in ml_blendJoints:
            mJnt.dagLock(True)
        
        
        ml_controls = mRigNull.msgList_get('controlsAll')
        self.UTILS.controls_lockDown(ml_controls)
    
        
        if not mBlock.scaleSetup:
            log.debug("|{0}| >> No scale".format(_str_func))
            ml_controlsToLock = copy.copy(ml_controls)
            if self.b_squashSetup:
                ml_handles = self.mRigNull.msgList_get('handleJoints') or []
                for mHandle in ml_handles:
                    if mHandle in ml_controlsToLock:
                        ml_controlsToLock.remove(mHandle)
                    
                """
                if self.md_roll:
                    for i in self.md_roll.keys():
                        mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
                        if mControlMid:
                            ml_controlsToLock.remove(mControlMid)"""
        
        
            for mCtrl in ml_controlsToLock:
                ATTR.set_standardFlags(mCtrl.mNode, ['scale'])
        else:
            log.debug("|{0}| >>  scale setup...".format(_str_func))
            
            
        self.mDeformNull.dagLock(True)
    
        #Close out ========================================================================================
        mBlock.blockState = 'rig'
        mRigNull.version = self.d_block['buildVersion']
        
        mBlock.UTILS.set_blockNullFormState(mBlock)
        self.UTILS.rigNodes_store(self)
        
        ml_rigNodes = mBlock.UTILS.rigNodes_get(mBlock)
        for node in ml_rigNodes:
            if mc.ls(node,type=['orientConstraint']):
                log.info("|{0}| >> Orient Node: {1}.".format(_str_func,node))
                ATTR.set(node,'interpType',2)
        
    
        #cgmGEN.func_snapShot(vars())
        return
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


def build_proxyMesh(self, forceNew = True,  puppetMeshMode = False, skin = False):
    """
    Build our proxyMesh
    """
    _short = self.p_nameShort
    _str_func = '[{0}] > build_proxyMesh'.format(_short)
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)

    _start = time.time()
    mBlock = self
    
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
    
    directProxy = mBlock.proxyDirect
    
    _side = BLOCKUTILS.get_side(self)
    
    ml_rigJoints = mRigNull.msgList_get('rigJoints',asMeta = True)
    if not ml_rigJoints:
        raise ValueError("No rigJoints connected")
    
    #>> If proxyMesh there, delete ------------------------------------------------------------------------- 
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

    if not mBlock.meshBuild:
        log.error("|{0}| >> meshBuild off".format(_str_func))                        
        return False        
    # Create ---------------------------------------------------------------------------
    #ml_segProxy = cgmMeta.validateObjListArg(self.atBuilderUtils('mesh_proxyCreate', ml_rigJoints,firstToStart=True),'cgmObject')
    
    # Create ---------------------------------------------------------------------------
    #Mesh build logic...
    _buildMesh = True
    if puppetMeshMode and ml_proxyExisting:
        _buildMesh = False
        ml_segProxy = ml_proxyExisting    
    
    if _buildMesh:
        log.warning("|{0}| >> building mesh...".format(_str_func))            
        
        _extendToStart = True
        _ballBase = False
        _ballMode = False
        if mBlock.proxyGeoRoot:
            _ballMode = mBlock.getEnumValueString('proxyGeoRoot')
            _ballBase=True

        log.info(cgmGEN.logString_sub(_str_func, 'proxy mesh plan'))
        log.info(cgmGEN.logString_msg(
            _str_func,
            'block={0} | profile={1} | proxyGeoCap={2} | proxyGeoRoot={3} | '
            'rigJoints={4} | extendToStart={5} | ballBase={6} ballMode={7}'.format(
                mBlock.p_nameShort,
                mBlock.blockProfile,
                mBlock.getEnumValueString('proxyGeoCap') if mBlock.hasAttr('proxyGeoCap') else 'n/a',
                _ballMode if mBlock.proxyGeoRoot else 'off',
                len(ml_rigJoints),
                _extendToStart,
                _ballBase,
                _ballMode)))
            
        ml_segProxy = cgmMeta.validateObjListArg(self.atUtils('mesh_proxyCreate',
                                                              ml_rigJoints,
                                                              firstToStart=True,
                                                              ballBase = _ballBase,
                                                              ballMode = _ballMode,
                                                              hardenEdges = self.proxyHardenEdge,
                                                              extendToStart=_extendToStart),
                                                 'cgmObject')
    
    
    if directProxy:
        _settings = mRigNull.settings.mNode
        log.debug("|{0}| >> directProxy... ".format(_str_func))    
    
    ml_united = []
    if puppetMeshMode:
        log.debug("|{0}| >> puppetMesh setup... ".format(_str_func))
        ml_moduleJoints = mRigNull.msgList_get('moduleJoints')
        
        for i,mGeo in enumerate(ml_segProxy):
            if ml_proxyExisting:
                mGeo = ml_proxyExisting[i].doDuplicate(po=False)
                mGeo.p_parent = False
                ATTR.break_connection(mGeo.mNode,'v')
                mGeo.v = True    
                
            ml_united.append(mGeo)    
            log.debug("{0} : {1}".format(mGeo, ml_moduleJoints[i]))
            if skin:
                MRSPOST.skin_mesh(mGeo,[ml_moduleJoints[i]])                
            else:
                mGeo.p_parent = ml_moduleJoints[i]
                mGeo.doStore('cgmName',str_partName)
                BLOCKUTILS.nameRoot_tagPartNode(mBlock, mGeo)
                mGeo.addAttr('cgmIterator',i+1)
                mGeo.addAttr('cgmType','proxyPuppetGeo')
                mGeo.doName()
                
            CORERIG.color_mesh(mGeo.mNode,_side,'main',transparent=False,proxy=True)
                
            
        if skin:
            if len(ml_united) > 1:
                _res = mc.polyUniteSkinned([mObj.mNode for mObj in ml_united],ch=False,objectPivot=True)
                _mesh = mc.rename(_res[0],'{0}_UnifiedPuppetProxy_geo'.format(self.p_nameBase))
                mc.rename(_res[1],'{0}_skinCluster'.format(_mesh))
                mMesh = cgmMeta.asMeta(_mesh)
    
                ml_segProxy = [mMesh]
            else:
                ml_segProxy = ml_united            
            
            
        mRigNull.msgList_connect('puppetProxyMesh', ml_segProxy)
        return ml_segProxy
        
    for i,mGeo in enumerate(ml_segProxy):
        mGeo.p_parent = ml_rigJoints[i]
        ATTR.copy_to(ml_rigJoints[0].mNode,'cgmName',mGeo.mNode,driven = 'target')
        mGeo.addAttr('cgmIterator',i+1)
        mGeo.addAttr('cgmType','proxyGeo')
        mGeo.doName()
        
        if directProxy:
            CORERIG.shapeParent_in_place(ml_rigJoints[i].mNode,mGeo.mNode,True,True)
            CORERIG.colorControl(ml_rigJoints[i].mNode,_side,'main',directProxy=True)
            
            for mShape in ml_rigJoints[i].getShapes(asMeta=True):
                ATTR.connect("{0}.visDirect".format(_settings), "{0}.overrideVisibility".format(mShape.mNode))
            
    
    for mProxy in ml_segProxy:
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
        
    BLOCKUTILS.puppetMesh_normalCheck(ml_segProxy)
    mRigNull.msgList_connect('proxyMesh', ml_segProxy)
    
    #l_args = [self.d_module['mPuppet'].displayLayer.mNode] + [mObj.mNode for mObj in ml_segProxy]
    #mc.editDisplayLayerMembers(*l_args,
    #                           noRecurse=True)
    
    
def controller_getDat(self):
    _str_func = 'controller_getDat'
    log.debug("|{0}| >>  {1}".format(_str_func,self)+ '-'*80)
    mRigNull = self.rigNull
    
    def checkList(l):
        ml = []
        for o in l:
            if mRigNull.getMessage(o):
                log.debug("|{0}| >>  Message found: {1} ".format(_str_func,o))                
                mObj = mRigNull.getMessage(o,asMeta=True)[0]
                if mObj not in ml:ml.append(mObj)
            elif mRigNull.msgList_exists(o):
                log.debug("|{0}| >>  msgList found: {1} ".format(_str_func,o))                
                _msgList = mRigNull.msgList_get(o)
                for mObj in _msgList:
                    if mObj not in ml:ml.append(mObj)
        return ml
    
    md = {}

    #Root...
    md['root'] =  checkList(['cog','rigRoot','limbRoot'])

    md['settings'] =  checkList(['mSettings','settings'])
    
    #Direct...
    md['direct'] = mRigNull.msgList_get('rigJoints')
    
    md['pivots'] = checkList(['pivot{0}'.format(n.capitalize()) for n in BLOCKSHARE._l_pivotOrder])
    
    #FK...
    md['fk'] = checkList(['leverFK','fkControl','controlsFK','controlsFK','controlFK'])
    md['fkReverse'] = checkList(['fkReverseControls'])
    
    md['noHide'] = md['root'] + md['settings']
    
    #IK... (same plug order as d_controlDat_links — controlsIK msgList = bezier pickwalk)
    md['ik'] = checkList(d_controlDat_links['ik'])
    #seg... (controlsIK module bezier + controlsSegmentBezier segmentType=bezier — build-time msgLists)
    md['segmentHandles'] = BEZIERIKBLOCK.controller_getDat_segment_handles_lane(mRigNull)
        
    return md
    
    
def uiBuilderMenu(self,parent = None):
    #uiMenu = mc.menuItem( parent = parent, l='Head:', subMenu=True)
    _short = self.p_nameShort
    
    mc.menuItem(en=False,
                label = "Segment")    
    mc.menuItem(ann = '[{0}] create joint helpers'.format(_short),
                c = cgmGEN.Callback(create_jointHelpers,self,**{'force':1}),
                label = "Create Joint Helpers")
    
    
    
    
    










