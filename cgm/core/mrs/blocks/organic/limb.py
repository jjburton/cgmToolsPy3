"""
------------------------------------------
cgm.core.mrs.blocks.organic.limb
Author: Josh Burton
email: cgmonks.info@gmail.com

Website : https://github.com/jjburton/cgmTools/wiki
------------------------------------------

================================================================
"""
__MAYALOCAL = 'LIMB'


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

def echoLogger():
    log.info('info')
    log.debug('debug')
    log.error('error')

# From Maya =============================================================
import maya.cmds as mc
import maya.mel as mel    

# From Red9 =============================================================
from Red9.core import Red9_Meta as r9Meta
#r9Meta.cleanCache()#<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<< TEMP!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

import cgm.core.cgm_General as cgmGEN
import cgm.core.lib.geo_Utils as GEO


import cgm.core.cgmPy.os_Utils as cgmOS
import cgm.core.cgmPy.path_Utils as cgmPATH
import cgm.core.mrs.assets as MRSASSETS
#path_assets = cgmPATH.Path(MRSASSETS.__file__).up().asFriendly()

import cgm.core.mrs.lib.ModuleControlFactory as MODULECONTROL

import cgm.core.rig.general_utils as CORERIGGEN
import cgm.core.lib.math_utils as MATH
import cgm.core.lib.transform_utils as TRANS
import cgm.core.lib.distance_utils as DIST
import cgm.core.lib.attribute_utils as ATTR
import cgm.core.tools.lib.snap_calls as SNAPCALLS
import cgm.core.classes.NodeFactory as NODEFACTORY
from cgm.core import cgm_RigMeta as cgmRigMeta
import cgm.core.lib.list_utils as LISTS
import cgm.core.lib.nameTools as NAMETOOLS
import cgm.core.lib.locator_utils as LOC
import cgm.core.rig.create_utils as RIGCREATE
import cgm.core.lib.string_utils as CORESTRING
#Prerig handle making. refactor to blockUtils
import cgm.core.lib.snap_utils as SNAP
import cgm.core.lib.rayCaster as RAYS
import cgm.core.lib.rigging_utils as CORERIG
import cgm.core.lib.curve_Utils as CURVES
import cgm.core.rig.constraint_utils as RIGCONSTRAINT
import cgm.core.lib.constraint_utils as CONSTRAINT
import cgm.core.lib.position_utils as POS
import cgm.core.rig.joint_utils as JOINT
import cgm.core.rig.ik_utils as IK
import cgm.core.mrs.lib.block_utils as BLOCKUTILS
import cgm.core.mrs.lib.blockShapes_utils as BLOCKSHAPES
import cgm.core.mrs.lib.shared_dat as BLOCKSHARE
import cgm.core.mrs.lib.builder_utils as BUILDUTILS
import cgm.core.lib.shapeCaster as SHAPECASTER
from cgm.core.cgmPy import validateArgs as VALID
import cgm.core.mrs.lib.rigShapes_utils as RIGSHAPES
import cgm.core.mrs.lib.rigFrame_utils as RIGFRAME
import cgm.core.mrs.lib.post_utils as MRSPOST
import cgm.core.rig.bezier_utils as RIGBEZIER
import cgm.core.rig.dynamic_utils as RIGDYN
import cgm.core.mrs.blocks.organic.segment as MRSSEGMENT
import cgm.core.mrs.lib.bezier_ik_block_utils as BEZIERIKBLOCK

#for m in RIGSHAPES,CURVES,BUILDUTILS,BLOCKSHAPES,CORERIG,RIGCONSTRAINT,MODULECONTROL,RIGFRAME:
#    reload(m)
import cgm.core.cgm_RigMeta as cgmRIGMETA

# From cgm ==============================================================
from cgm.core import cgm_Meta as cgmMeta

#=============================================================================================================
#>> Block Settings
#=============================================================================================================
__version__ = cgmGEN.__RELEASESTRING

# TEMP: digit rigSetup skips scaleSetup dyn-parent / scaleSpace pass (remove when finger attach stable)
_LIMB_TEMP_SKIP_SCALE_SETUP_DIGIT = True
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
                       'rig_blendFrame',
                       'rig_pivotSetup',
                       'rig_segments',
                       'rig_cleanUp']

d_wiring_skeleton = {'msgLinks':['moduleTarget'],
                     'msgLists':['moduleJoints','skinJoints']}
d_wiring_prerig = {'msgLinks':['prerigNull','noTransPrerigNull'],
                   'msgLists':['prerigHandles']}
d_wiring_form = {'msgLinks':['formNull','noTransFormNull','prerigLoftMesh','orientHelper'],
                     'msgLists':['formHandles']}
d_wiring_define = {'msgLinks':['defineNull']}


d_attrStateMask = {'define':[],
                   'form':['loftList'],
                   'prerig':['addBall',
                             'addLeverBase',
                             'addLeverEnd',
                             'addToe',
                             'buildEnd'],
                   'squashStretch':['squashSkipAim','segmentStretchBy'],
                   'skeleton':[],
                   'rig':[ 'ikExtendSetup','ikLeverEndLock','ikRollSetup', 'ikRPAim','ikOrientEndTo','segmentType',
                           'segmentEndHandleUp',
                           'ikRP_pos_mult','segmentMidIKSetup','ikSplineBezierMode',
                           'mainRotAxis',  'followParentBank',],
                   'vis':['visRotatePlane']}


l_createUI_attrs = ['attachPoint','attachIndex',
                    'addCog','addPivot','addScalePivot','addAim',
                    'numControls',
                    'numSubShapers','loftShape',
                    'ikSetup','segmentStretchBy','ikSplineBezierMode',
                    'root_dynParentMode',
                    'root_dynParentScaleMode',
                    'ikDynParentMode',
                    'fkDynParentMode',
                    'segmentType',
                    'buildEnd']

#>>>Profiles =====================================================================================================
d_build_profiles = {
    'unityLow':{'shared':{'numRoll':0,
                          'scaleSetup':False},
                'leg':{'addToe':'none',
                       'addBall':'none'},
                'finger':{'numRoll':0},
                'thumb':{'numRoll':0},
                'nub':{'numRoll':0},
                'toe':{'numRoll':0},
                },
    'unityMed':{'shared':{'numRoll':1,
                          'scaleSetup':False},
               'finger':{'numRoll':0},
               'thumb':{'numRoll':0},
               'nub':{'numRoll':0},               
               'toe':{'numRoll':0},
               },
    'unityToon':{'shared':{'squashMeasure':'arcLen',
                            'squash':'simple',
                            'scaleSetup':True,
                            'root_dynParentScaleMode':'space',
                            'root_dynParentMode':'space',
                            'numRoll':3,
                            'segmentType':'curve',
                            'segmentStretchBy':'scale',
                            },
                 'finger':{'numRoll':0},
                 'toe':{'numRoll':0},
                 'nub':{'numRoll':0},                 
                 'thumb':{'numRoll':0},
                 },
    'unityToonMobile':{'shared':{'squashMeasure':'arcLen',
                                 'squash':'simple',
                                 'scaleSetup':True,
                                 'root_dynParentScaleMode':'space',
                                 'root_dynParentMode':'space',
                                 'numRoll':0,
                                 'segmentType':'curve',
                                 'segmentStretchBy':'scale',
                                 
                                 },
                 'finger':{'numRoll':0},
                 'toe':{'numRoll':0},
                 'nub':{'numRoll':0},                 
                 'thumb':{'numRoll':0},
                 },        
    'unityHigh':{'shared':{'numRoll':3,
                           'scaleSetup':False},
                'finger':{'numRoll':0},
                'thumb':{'numRoll':0},
                'nub':{'numRoll':0},                
                'toe':{'numRoll':0},
                           },
    'feature':{'shared':{'numRoll':3,
                         'squashMeasure':'pointDist',
                         'squash':'both',                         
                         'scaleSetup':True},
               'finger':{'numRoll':0},
               'thumb':{'numRoll':0},
               'toe':{'numRoll':0},
               }}

d_block_profiles = {
'default':{'nameList':['start','mid','end'],
           'shapeDirection':'z+',
           'loftShape':'circle',
           'addBall':'none',
           'addToe':'none',
               },
'leg digitgrade front':{
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'quad',
    'position':'front',
    'loftSetup':'loftList',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'pad',
    'numControls':3,
    'numShapers':4,
    'numSubShapers':4,
    'ikRPAim':'default',
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['clav','shoulder','elbow','wrist','ball','end'],
    'formEndAim':'block',
    'proxyLoft':3,
    #'hasEndJoint':True,
    'buildEnd':'dag',    
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'joint',
    'addLeverEnd':'joint',
    'loftList':['widePos','wideUp','wideDown','circle'],
    'loftShapeEnd':'circle',
    'shapeDirection':'y-',
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,8,79],
    'baseDat':{'rp':[0,0,-1],'up':[0,0,1],'lever':[1,0,0]},
    },
'shortEar':
{'addBall': 'none',
 'addCog': False,
 'addLeverBase': 'none',
 'addLeverEnd': 'none',
 'addToe': 'none',
 'attachIndex': 0,
 'attachPoint': 'end',
 'baseSizeX': 17.765552520751953,
 'baseSizeY': 8.737809181213379,
 'baseSizeZ': 14.744741439819336,
 'buildEnd': 'dag',
 'buildProfile': 'unityToon',
 'castVector': 'out',
 'cgmName': 'ear',
 'followParentBank': True,
 'formEndAim': 'back',
 'ikEnd': 'default',
 'ikExtendSetup': 'aim',
 'ikOrientEndTo': 'previous',
 'ikOrientToWorld': True,
 'ikRPAim': 'default',
 'ikRollSetup': 'control',
 'ikSetup': 'rp',
 'jointRadius': 3.6652671087524715 / BLOCKSHARE.f_jointRadiusAutoDivisor,
 'loftList_0': 'wideDown',
 'loftList_1': 'wideDown',
 'loftList_2': 'wideDown',
 'loftSetup': 'default',
 'loftShape': 'wideDown',
 'loftShapeEnd': 'wideUp',
 'loftShapeStart': 'squareRoundUp',
 'mainRotAxis': 'out',
 'nameList_0': 'earBase',
 'nameList_1': 'earEnd',
 'numControls': 2,
 'numJoints': 0.0,
 'numRoll': 0,
 'numShapers': 2,
 'numSpacePivots': 2,
 'numSubShapers': 3,
 'numSubShapers_0': 3,
 'proxyDirect': False,
 'proxyGeoRoot': 'loft',
 'proxyLoft': 'default',
 'ribbonAim': 'stable',
 'ribbonParam': 'blend',
 'rigSetup': 'default',
 'rollCount_0': 0,
 'scaleSetup': True,
 'segmentMidIKControl': True,
 'segmentType': 'ribbon',
 'settingsDirection': 'up',
 'settingsPlace': 'end',
 'shapeDirection': 'z+',
 'shapersAim': 'none',
 'spaceSwitch_direct': False,
 'squash': 'simple',
 'squashExtraControl': True,
 'squashFactorMax': 1.0,
 'squashFactorMin': 1.0,
 'squashInflateFactorMax': 1.0,
 'squashInflateFactorMin': 0.0,
 'squashInflateFactorMode': 'midPeak',
 'squashMeasure': 'arcLength'},
'leg digitgrade rear':{
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'quad',
    'position':'rear',
    'loftSetup':'loftList',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'pad',
    'numControls':3,
    'numShapers':4,    
    'numSubShapers':4,
    'ikRPAim':'default',
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['hip','knee','ankle','ball','toe','end'],
    'formEndAim':'block',
    'buildEnd':'dag',
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'none',
    'addLeverEnd':'joint',
    'loftList':['widePos','wideUp','wideDown','circle'],
    'loftShapeEnd':'circle',
    'proxyLoft':3,
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[12,20,81],
    'baseDat':{'rp':[0,0,1],'up':[0,0,1],'lever':[1,0,0]},
    },

'leg ungulate front':{
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'quad',
    'position':'front',
    'loftSetup':'loftList',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'pad',
    'numControls':3,    
    'numShapers':5,    
    'numSubShapers':4,
    'ikRPAim':'default',
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['clav','shoulder','elbow','wrist','ball','end'],
    'formEndAim':'block',
    'proxyLoft':3,
    
    'buildEnd':'joint',
    'ikRollSetup':'control',
    'addBall':'joint',
    'addToe':'none',
    'addLeverBase':'joint',
    'addLeverEnd':'joint',
    'loftList':['widePos','wideUp','wideDown','circle','circle'],
    'loftShapeEnd':'circle',
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,8,79],
    'baseDat':{'rp':[0,0,-1],'up':[0,0,1],'lever':[1,0,0]},
    },
'leg ungulate rear':{
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'quad',
    'position':'rear',
    'loftSetup':'loftList',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'pad',
    'numControls':3,
    'numShapers':5,    
    'numSubShapers':4,
    'ikRPAim':'default',
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['hip','knee','ankle','ball','toe','end'],
    'formEndAim':'block',
    'proxyLoft':3,
    
    'buildEnd':'joint',
    'ikRollSetup':'control',
    'addBall':'joint',
    'addToe':'none',
    'addLeverBase':'none',
    'addLeverEnd':'joint',
    'loftList':['widePos','wideUp','wideDown','circle','circle'],
    'loftShapeEnd':'circle',
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[12,20,81],
    'baseDat':{'rp':[0,0,1],'up':[0,0,1],'lever':[1,0,0]},
    },

'leg crab':{
    'addCog':False,
    'cgmName':'leg',
    'loftShape':'squircleDiamond',
    'loftSetup':'loftList',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'addLeverEnd':True,
    'settingsDirection':'up',
    'ikEnd':'bank',
    'numControls':3,
    'numShapers':4,    
    'numSubShapers':3,
    'ikRPAim':'default',
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['hip','knee','ankle','ball','toe'],
    'formEndAim':'block',
    'ikOrientEndTo':'previous',
    'buildEnd':'joint',
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'none',
    'addLeverEnd':'joint',
    'loftList':['wideUp','squircleDiamond','wideUp','squircleDiamond','circle'],
    'loftShapeEnd':'wideUp',
    'proxyLoft':3,
    'shapeDirection':'y-',
    'ikExtendSetup':'springFull',
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,13,70],
    'baseDat':{'rp':[1,1,0],'up':[-1,0,0],'lever':[1,0,0]},
          },

'leg plantigrade rear':{
    'numSubShapers':2,
    'addCog':False,
    'cgmName':'leg',
    'loftShape':'circle',
    'loftSetup':'default',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'foot',
    'ikRPAim':'default',    
    'numControls':3,
    'numShapers':3,    
    'numSubShapers':3,
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['hip','knee','ankle','ball','toe'],
    'formEndAim':'block',
    
    'buildEnd':'dag',
    'ikRollSetup':'control',
    'addBall':'joint',
    'addToe':'joint',
    'addLeverBase':'none',
    'addLeverEnd':'none',
    'loftList':['wideNeg','wideDown','circle'],
    'loftShapeEnd':'wideUp',
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,13,70],
    'baseDat':{'rp':[0,0,1],'up':[0,0,1],'lever':[1,0,0], 'baseSize':[11.6,13,70]},    
       },
'leg plantigrade front':{
    'numSubShapers':2,
    'addCog':False,
    'cgmName':'leg',
    'loftShape':'circle',
    'loftSetup':'default',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikEnd':'foot',
    'ikRPAim':'default',    
    'numControls':3,
    'numShapers':3,    
    'numSubShapers':3,
    'numSubShapersDatList':[1,3,3,4],
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['clav','shoulder','elbow','wrist','pad'],
    'formEndAim':'block',
    'attachPoint':'end',
    'buildEnd':'dag',
    'ikRollSetup':'control',
    'addBall':'joint',
    'addToe':'none',
    'addLeverBase':'joint',
    'addLeverEnd':'none',
    'loftList':['wideNeg','wideDown','circle'],
    'loftShapeEnd':'wideUp',
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,13,70],
    'baseDat':{'rp':[0,0,1],'up':[0,0,1],'lever':[1,0,0], 'baseSize':[11.6,13,70]},    
       },

'leg unigrade':{
    'numSubShapers':2,
    'addCog':False,
    'cgmName':'leg',
    'loftShape':'circle',
    'loftSetup':'default',
    'settingsPlace':'end',
    'settingsDirection':'down',
    'ikSetup':'rp',
    'ikRPAim':'default',    
    'numControls':3,
    'numShapers':3,    
    'numSubShapers':3,
    'rigSetup':'default',
    'mainRotAxis':'out',
    'nameList':['hip','knee','tip'],
    'formEndAim':'block',
    'ikOrientEndTo':'previous',    
    'ikEnd':'default',    
    'buildEnd':'joint',
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'none',
    'addLeverEnd':'none',
    'loftList':['wideNeg','wideDown','squircle'],
    'loftShapeEnd':'wideUp',
    'shapeDirection':'y-',
    
    'baseAim':[0,-1,0],
    'baseUp':[0,0,1],
    'baseSize':[11.6,13,70],
    'baseDat':{'rp':[0,0,1],'up':[0,0,1],'lever':[1,0,0]},    
       },

'arm':{
    'numSubShapers':2,
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'arm',
    'loftShape':'circle',
    'loftSetup':'default',
    'settingsPlace':'end',
    'ikSetup':'rp',
    'ikEnd':'hand',
    'numSubShapers':3,
    'mainRotAxis':'up',
    'numControls':3,
    'numShapers':3,    
    'ikRPAim':'free',
    'rigSetup':'default',
    'nameList':['clav','shoulder','elbow','wrist'],

    'buildEnd':'joint',
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'joint',
    'addLeverEnd':'none',
    'loftList':['circle','widePos','squircle'],
    'loftShapeEnd':'wideUp',
    'shapeDirection':'x-',
    
    'baseAim':[-1,0,0],
    'baseSize':[14,9,76],
    'baseDat':{'lever':[1,0,0],'rp':[0,0,-1],'up':[0,1,0]},
    
       },
'wing':{
    'numSubShapers':2,
    'addCog':False,
    'attachPoint':'end',
    'cgmName':'wing',
    'loftShape':'circle',
    'loftSetup':'default',
    'settingsPlace':'end',
    'ikSetup':'rp',
    'ikEnd':'hand',
    'numSubShapers':3,
    'mainRotAxis':'out',
    'numControls':3,
    'numShapers':4,    
    'ikRPAim':'free',
    'rigSetup':'default',
    'nameList':['clav','shoulder','elbow','wrist'],
    'buildEnd':'dag',
    'ikRollSetup':'control',
    'addBall':'none',
    'addToe':'none',
    'addLeverBase':'joint',
    'addLeverEnd':'none',
    'loftList':['circle','widePos','widePos','widePos'],
    'loftShapeEnd':'wideUp',
    'shapeDirection':'x-',
    
    'baseAim':[-1,0,0],
    'baseSize':[14,9,76],
    'baseDat':{'lever':[1,0,0],'rp':[0,-1,0],'up':[0,1,0]},
       },
'finger':{'numSubShapers':2,
          'addCog':False,
          'attachPoint':'end',
          'loftShape':'wideDown',
          'loftSetup':'loftList',
          'settingsPlace':'start',
          'ikSetup':'rp',
          'ikEnd':'tipBase',
          'numControls':4,
          'numShapers':4,          
          'numRoll':0,
          'ikRPAim':'default',              
          'rigSetup':'digit',
          'mainRotAxis':'out',                             
          'offsetMode':'default',
          'followParentBank':True,              
          'nameList':['index'],
          'scaleSetup':False,
          
          'buildEnd':'dag',
          'ikRollSetup':'control',
          'addBall':'none',
          'addToe':'none',
          'addLeverBase':'joint',
          'addLeverEnd':'none',
          'loftList':['wideDown','wideDown','wideDown','digit'],                            
          'loftShapeEnd':'wideUp',
          'segmentType':'curve',
          
          'shapeDirection':'z+',
          
          'baseAim':[0,0,1],
          'baseUp':[0,1,0],
          'baseSize':[3,2.5,13],
          'baseDat':{'lever':[0,0,-1],'rp':[0,1,0],'up':[0,1,0]},
          },

'toe':{'numSubShapers':1,
       'addCog':False,
       'attachPoint':'end',
       'loftShape':'wideDown',
       'loftSetup':'default',
       'settingsPlace':'end',
       'ikSetup':'rp',
       'ikEnd':'tipBase',
       'numControls':4,
       'numShapers':4,       
       'numRoll':0,
       'ikRPAim':'default',
       'rigSetup':'digit',
       'mainRotAxis':'out',
       'numSpacePivots':0,
       'offsetMode':'default',
       'followParentBank':True,           
       'nameList':['index'],
       'scaleSetup':False,
       'segmentType':'curve',
       'buildEnd':'dag',
       'ikRollSetup':'control',
       'addBall':'none',
       'addToe':'none',
       'addLeverBase':'joint',
       'addLeverEnd':'none',
       'loftList':['wideDown','wideDown','wideDown','digit'],                            
       'loftShapeEnd':'wideUp',
       
       'shapeDirection':'z+',
       
       'baseAim':[0,0,1],
       'baseUp':[0,1,0],
       'baseSize':[3,2.5,13],
       'baseDat':{'lever':[0,0,-1],'rp':[0,1,0],'up':[0,1,0]},
       },

'thumb':{'numSubShapers':2,
          'addCog':False,
          'attachPoint':'end',
          'loftShape':'wideDown',
          'loftSetup':'loftList',
          'settingsPlace':'start',
          'ikSetup':'rp',
          'ikEnd':'tipBase',
          'numControls':4,
          'numShapers':4,          
          'numRoll':0,
          'ikRPAim':'default',              
          'rigSetup':'digit',
          'mainRotAxis':'out',
          'followParentBank':True,              
          'offsetMode':'default',
          'nameList':['thumb'],
          'scaleSetup':False,
          'segmentType':'curve',
          
          'buildEnd':'dag',
          'ikRollSetup':'control',
          'addBall':'none',
          'addToe':'none',
          'addLeverBase':'none',
          'addLeverEnd':'none',
          'loftList':['wideNeg','wideDown','wideDown','digit'],              
          'loftShapeEnd':'wideUp',
          'shapeDirection':'z+',
          
          'baseAim':[0,0,1],
          'baseUp':[0,1,0],
          'baseSize':[3,2.5,13],
          'baseDat':{'lever':[1,0,-1],'rp':[1,0,0],'up':[1,0,0]},              
          },    

'nub':{'numSubShapers':2,
       'addCog':False,
       'attachPoint':'end',
       'cgmName':'nub',
       'loftShape':'wideDown',
       'loftSetup':'default',
       'settingsPlace':'end',
       'ikSetup':'rp',
       'ikEnd':'tipEnd',
       'numControls':1,
       'numShapers':2,       
       'numRoll':0,
       'ikRPAim':'default',
       'rigSetup':'digit',
       'mainRotAxis':'out',
       #'hasEndJoint':False,
       'followParentBank':True,           
       'nameList':['nub'],
       'scaleSetup':False,
       'buildEnd':'joint',
       'ikRollSetup':'control',
       'addBall':'none',
       'addToe':'none',
       'addLeverBase':'none',
       'addLeverEnd':'none',
       'shapeDirection':'z+',
       
       'ikOrientEndTo':'previous',    
       
       'baseAim':[0,0,1],
       'baseUp':[0,1,0],
       'baseSize':[10,10,20],
       'baseDat':{'lever':[0,0,-1],'rp':[0,1,0],'up':[0,1,0]},                               
       },
'wingFrame':{'numSubShapers':2,
       'addCog':False,
       'attachPoint':'closest',
       'cgmName':'wingFrame',
       'loftShapeStart':'squircleDiamond',
       'loftShapeEnd':'squircleDiamond',
       'loftShape':'squircleDiamond',
       'loftSetup':'default',
       'settingsPlace':'end',
       'ikSetup':'rp',
       'ikEnd':'tipEnd',
       'numControls':2,
       'numShapers':4,
       'numSubShapers':1,
       'numRoll':0,
       'ikRPAim':'default',
       'rigSetup':'digit',
       'mainRotAxis':'out',
       'loftList':['squircleDiamond','squircleDiamond','squircleDiamond','squircleDiamond'],
       'followParentBank':True,           
       'nameList':['nub'],
       'scaleSetup':False,
       'buildEnd':'joint',
       'ikRollSetup':'control',
       'addBall':'none',
       'addToe':'none',
       'addLeverBase':'none',
       'addLeverEnd':'none',
       'shapeDirection':'z+',
       'baseAim':[0,0,1],
       'baseUp':[0,1,0],
       'baseSize':[10,10,20],
       'baseDat':{'lever':[0,0,-1],'rp':[0,1,0],'up':[0,1,0]},
       'meshBuild':False,
       },    

   }

d_placeHolder = {
'wingBase':{'numSubShapers':2,
            'addCog':False,
            'attachPoint':'end',
            'cgmName':'wing',
            'loftShape':'widePos',
            'loftSetup':'default',
            'settingsPlace':'end',
            'ikSetup':'rp',
            'ikEnd':'none',
            'numSubShapers':3,
            'mainRotAxis':'up',
            'numControls':3,
            'numShapers':3,            
            'ikRPAim':'free',
            'addLeverBase':True,
            'hasLeverJoint':True,
            'hasBallJoint':False,
            'buildEnd':'dag',
            'rigSetup':'default',
            'nameList':['clav','shoulder','elbow','wrist'],
            'shapeDirection':'x-',
            
            'baseAim':[-1,0,0],
            'baseSize':[14,9,76],
            'baseDat':{'lever':[1,0,0],'rp':[0,0,-1],'up':[0,1,0]},
            },}

#>>>Attrs =====================================================================================================
l_attrsStandard = ['side',
                   'position',
                   #'baseUp',
                   'baseAim',
                   'addCog',
                   'nameList',
                   'castVector',
                   'attachPoint',
                   'attachIndex',
                   'formEndAim',
                   'loftSides',
                   'loftDegree',
                   'loftList',
                   'loftSplit',
                   'loftShape',
                   'ikSetup',
                   'scaleSetup',
                   'numControls',
                   'numShapers',
                   'numRoll',
                   'offsetMode',
                   'settingsDirection',
                   'numSpacePivots',
                   'ikOrientToWorld',
                   'squashMeasure',
                   'squash',
                   'squashExtraControl',
                   'squashInflateControl',
                   'squashFactorMax',
                   'squashFactorMin',
                   'squashInflateFactorMode',
                   'squashInflateFactorMax',
                   'squashInflateFactorMin',
                   'squashSkipAim',
                   'ribbonAim',
                   'ribbonParam',
                   'visRotatePlane',
                   'visLabels',
                   'visProximityMode',
                   'visJointHandle',
                   'meshBuild',
                   'proxyHardenEdge',                   
                   #'ribbonConnectBy': 'constraint:matrix',
                   'jointRadius',
                   'shapeDirection',
                   'segmentMidIKControl',
                   'spaceSwitch_direct',
                   'proxyGeoRoot',
                   'proxyDirect',
                   'proxyBuild',
                   'controlOffsetMult',
                   'root_dynParentMode',
                   'root_dynParentScaleMode',
                   'ikDynParentMode',
                   'fkDynParentMode',
                   'fkDynParentSetup',
                   'numSubShapers',#...with limb this is the sub shaper count as you must have one per handle
                   #'buildProfile',
                   'moduleTarget']

d_attrsToMake = {'visMeasure':'bool',
                 'followParentBank':'bool',                 
                 'proxyShape':'cube:sphere:cylinder',
                 'ikRollSetup':'attribute:control',
                 'buildEnd':'dag:joint',                
                 'addBall':'none:dag:joint',
                 'addToe':'none:dag:joint',
                 'addLeverBase':'none:dag:joint',
                 'addLeverEnd':'none:dag:joint',
                 'proxyLoft':'default:toEnd:toStart:toBoth',
                 'proxyEnd':'default:foot',      
                 'ikExtendSetup':'aim:rpFull:spingFull',
                 'mainRotAxis':'up:out',
                 'settingsPlace':'start:end',
                 'ikRPAim':'default:free',
                 'blockProfile':'string',#':'.join(d_block_profiles.keys()),
                 'rigSetup':'default:digit',#...this is to account for some different kinds of setup
                 'ikEnd':'default:bank:foot:pad:hand:tipBase:tipEnd:tipMid:tipCombo:proxy:ball:wobble',
                 'ikRP_pos_mult':'float',
                 #'ikBase':'none:fkRoot',
                 #'hasLeverJoint':'bool',
                 #'hasEndJoint':'bool',
                 #'hasBallJoint':'bool',
                 #'ikEndIndex':'int',
                 'shapersAim':'none:toEnd:chain',
                 'loftSetup':'default:loftList',
                 'loftShapeStart':BLOCKSHARE._d_attrsTo_make['loftShape'],
                 'loftShapeEnd':BLOCKSHARE._d_attrsTo_make['loftShape'],
                 'segmentType':'ribbon:ribbonLive:curve:linear:parent:bezier',
                 'ikOrientEndTo':'end:previous',
                 'ikLeverEndLock':'none:outNeg',
                 'segmentStretchBy':'translate:scale',
                 'ikSplineBezierMode':BLOCKSHARE._d_attrsTo_make['ikSplineBezierMode'],
                 'squashInflateFactorMax':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMax'),
                 'squashInflateFactorMin':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMin'),
                 'squashInflateFactorMode':BLOCKSHARE._d_attrsTo_make.get(
                     'squashInflateFactorMode'),
                 'squashSkipAim':'bool',
                 'segmentMidIKSetup':'none:ribbon:ribbonLive:prntConstraint:linearTrack:cubicTrack',
                 'segmentEndHandleUp':'stableUp:last',
                 #'buildSpacePivots':'bool',
                 #'nameIter':'string',
                 #'numControls':'int',
                 #'numSubShapers':'int',
                 #'numJoints':'int'
                 }

d_defaultSettings = {'version':__version__,
                     #'baseSize':MATH.get_space_value(__dimensions[1]),
                     'numControls': 3,
                     'numShapers':3,
                     'ikRP_pos_mult':1.0,
                     'controlOffsetMult':1.0,
                     'loftSetup':0,
                     'formEndAim':1,
                     'loftShape':0,
                     'ikOrientToWorld':True,
                     'numSubShapers':3,
                     'nameLever':'clav',
                     'nameBall':'ball',
                     'nameToe':'toe',
                     'followParentBank':True,  
                     'fkDynParentMode':'orient',
                     'fkDynParentSetup':True,                
                     'ikEnd':'tipEnd',
                     'ikRPAim':'default',
                     'visJointHandle':1,
                     'castVector':'out',
                     'buildEnd':'dag',
                     'addBall':'joint',
                     'addToe':'joint',
                     'addLeverBase':'none',
                     'meshBuild':True,
                     'addLeverEnd':'none',                     
                     'visLabels':True,
                     'segmentStretchBy':'scale',
                     'segmentEndHandleUp':'stableUp',
                     'ikSplineBezierMode':'uniform',
                     'settingsDirection':'up',
                     'numSpacePivots':2,
                     'settingsPlace':1,
                     'proxyEnd':'foot',
                     #'hasEndJoint':True,
                     'loftList':['square','circle','square'],
                     'loftShapeStart':'squareRoundUp',
                     'loftShapeEnd':'wideUp',
                     'loftSides': 10,
                     'loftSplit':1,
                     'loftDegree':'linear',
                     'numRoll':0,
                     'proxyBuild':True,
                     'ribbonParam':'blend',
                     'ikOrientEndTo':'end',
                     'proxyDirect':True,
                     'nameList':['',''],
                     'blockProfile':'leg',
                     'attachPoint':'base',
                     'proxyGeoRoot':1,
                     'buildSpacePivots':True,
                     'visRotatePlane':True,
                     'squashMeasure':'arcLength',
                     'squash':'both',
                     'squashExtraControl':True,
                     'squashInflateControl':True,
                     'ribbonAim':'stable',
                     'squashFactorMax':1.0,
                     'squashFactorMin':0.0,
                     'squashInflateFactorMax':1.0,
                     'squashInflateFactorMin':0.0,
                     'squashSkipAim':True,
                     'segmentMidIKControl':True,
                     'segmentMidIKSetup':'ribbon',
                     'segmentType':'curve',
                     'jointRadius':.1,
                     'visRotatePlane':False,
                     'baseDat':{'lever':[0,0,-1],'rp':[0,1,0],'up':[0,1,0]},                               
                     
                     }
_l_hiddenAttrs = ['baseAim','baseSize','baseUp']

#d_preferredAngles = {'head':[0,-10, 10]}#In terms of aim up out for orientation relative values, stored left, if right, it will invert
#d_rotationOrders = {'head':'yxz'}



#=============================================================================================================
#>> AttrMask 
#=============================================================================================================
_d_attrStateOn = {0:['addLeverBase'],
                  1:['addBall','addLeverEnd','addToe'],
                  2:['ikExtendSetup','ikRPAim','ikRollSetup',
                    'followParentBank'],
                  3:[],
                  4:['proxyGeoRoot','proxyLoft']}

_d_attrStateOff = {0:[],
                   1:[],
                   2:[],
                   3:[],
                   4:['ikExtendSetup','ikRPAim','ikRollSetup',
                      'addBall','addLeverBase','addLeverEnd','addToe',
                      'followParentBank']}


d_attrProfileMask = {'arm':['addBall','addLeverEnd','addToe']}

for k in ['finger','thumb','toe','nub']:
    d_attrProfileMask[k] = d_attrProfileMask['arm']

#=============================================================================================================
#>> Define
#=============================================================================================================
def define(self):
    _str_func = 'define'    
    log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
    log.debug(self)
    
    _short = self.mNode
    
    for a in _l_hiddenAttrs:
        if ATTR.has_attr(_short,a):
            ATTR.set_hidden(_short,a,True)
    
    ATTR.set_min(_short, 'numControls', 1)
    ATTR.set_min(_short, 'numShapers', 2)        
    ATTR.set_min(_short, 'numRoll', 0)
    ATTR.set_min(_short, 'loftSides', 3)
    ATTR.set_min(_short, 'loftSplit', 1)
    ATTR.set_min(_short, 'numSubShapers', 0)
    
    ATTR.set_alias(_short,'sy','blockScale')    
    self.setAttrFlags(attrs=['sx','sz','sz'])
    self.doConnectOut('sy',['sx','sz'])    
    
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
    
    #_sizeSub = _size / 2.0
    log.debug("|{0}| >>  Size: {1}".format(_str_func,_size))
    """
    _crv = CURVES.create_fromName(name='locatorForm',
                                  direction = 'z+', size = _size * 2.0)
    
    SNAP.go(_crv,self.mNode,)
    CORERIG.override_color(_crv, 'white')
    CORERIG.shapeParent_in_place(self.mNode,_crv,False)
    self.addAttr('cgmColorLock',True,lock=True,hidden=1)"""
    
    mHandleFactory = self.asHandleFactory()        
    mDefineNull = self.atUtils('stateNull_verify','define')
    mNoTransformNull = self.atUtils('noTransformNull_verify','define')
    
    
    """
    #Rotate Group ==================================================================
    mRotateGroup = cgmMeta.validateObjArg(mDefineNull.doGroup(True,False,
                                                              asMeta=True,
                                                              typeModifier = 'rotate'),
                                          'cgmObject',
                                          setClass=True)
    mRotateGroup.p_parent = mDefineNull"""
    
    self.atUtils('shapeDirection_toBaseDat')
    
    #Aim Controls ==================================================================
    _d = {'start':{'color':'white'},
          'end':{'color':'white','defaults':{'tz':1}},
          'up':{'color':'greenBright','defaults':{'ty':.5}},
          'rp':{'color':'redBright','defaults':{'tx':.5}},
          'lever':{'color':'orange','defaults':{'tz':-.25}}}
    
    for k,d in list(_d.items()):
        d['arrow'] = 1
        
    md_handles = {}
    ml_handles = []
    md_vector = {}
    md_jointLabels = {}
    
    _l_order = ['end','up','rp','lever','start']
    
        
    _resDefine = self.UTILS.create_defineHandles(self, _l_order, _d, _size,
                                                 rotVecControl=True,
                                                 blockUpVector = self.baseDat['up'],
                                                 startScale=True)
    #_resDefine = self.UTILS.create_defineHandles(self, _l_order, _d, _size)
    self.UTILS.define_set_baseSize(self)
    md_vector = _resDefine['md_vector']
    md_handles = _resDefine['md_handles']
    
    mLeverGroup = mDefineNull.doCreateAt('null',setClass='cgmObject')
    mLeverGroup.p_parent = mDefineNull
    mLeverGroup.rename('lever_null')
    mLeverGroup.doConnectIn('visibility',"{0}.addLeverBase".format(self.mNode))
    
    md_handles['lever'].p_parent = mLeverGroup
    md_vector['lever'].p_parent = mLeverGroup
    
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
    
    BLOCKSHAPES.addJointRadiusVisualizer(self, mNoTransformNull)
    self.UTILS.controller_walkChain(self,_resDefine['ml_handles'],'define')
    
    
    return


#=============================================================================================================
#>> Form
#=============================================================================================================    
def formDelete(self):
    try:
        _str_func = 'formDelete'
        log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        for k in ['end','rp','up','lever','start']:
            mHandle = self.getMessageAsMeta("define{0}Helper".format(k.capitalize()))
            if mHandle:
                l_const = mHandle.getConstraintsTo(typeFilter=['point','orient','parent'])
                if l_const:
                    log.debug("currentConstraints...")
                    pos = mHandle.p_position
                    
                    for i,c in enumerate(l_const):
                        log.info("    {0} : {1}".format(i,c))
                    mc.delete(l_const)
                    mHandle.p_position = pos
                    
                mHandle.v = True
                mHandle.template = False
                
                if k == 'end':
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
                
            mHandle = self.getMessageAsMeta("vector{0}Helper".format(k.capitalize()))
            if mHandle:
                mHandle.template=False
                
                 
            
        self.defineLoftMesh.v = True
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
    
def form(self):
    _str_func = 'form'
    log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
    log.debug("{0}".format(self))
    
    
    #ATTR.datList_connect(self.mNode, 'rollCount', [self.numRoll for i in range(self.numControls - 1)])
    #l_rollattrs = ATTR.datList_getAttrs(self.mNode,'rollCount')
    #for a in l_rollattrs:
    #    ATTR.set_standardFlags(self.mNode, l_rollattrs, lock=False,visible=True,keyable=True)
    
    #Initial checks =====================================================================================
    log.debug("|{0}| >> Initial checks...".format(_str_func)+ '-'*40)
    _short = self.p_nameShort
    _side = self.UTILS.get_side(self)
        
    _l_basePosRaw = self.datList_get('basePos') or [(0,0,0)]
    _l_basePos = [self.p_position]
    
    
    _ikSetup = self.getEnumValueString('ikSetup')
    _ikEnd = self.getEnumValueString('ikEnd')
    _loftSetup = self.getEnumValueString('loftSetup')
            

    #LenSub shapers -------------------------------------------------------------------
    if self.numSubShapers:
        _cnt = self.numShapers-1
        if self.addLeverBase:
            _cnt +=1
            
        self.atUtils('datList_validate',datList='numSubShapers',
                                count=_cnt,
                                defaultAttr='numSubShapers',forceEdit=0)
    
    
    """
    _dat = self.datList_get('numSubShapers')
    _diff = _cnt - len(_dat)
    if len(_dat) < _cnt:
        #l_subs = [self.numSubShapers for i in xrange(self.numShapers-1)]
        for i in range(0,_diff):
            self.datList_append('numSubShapers', self.numSubShapers)        
            """
                    
    #Get base dat =====================================================================================    
    log.debug("|{0}| >> Base dat...".format(_str_func)+ '-'*40)
    
    #Old method...
    mRootUpHelper = self.vectorUpHelper    
    _mVectorAim = MATH.get_obj_vector(self.vectorEndHelper.mNode,asEuclid=True)
    _mVectorUp = MATH.get_obj_vector(mRootUpHelper.mNode,'y+',asEuclid=True)
    _worldUpVector = [_mVectorUp.x,_mVectorUp.y,_mVectorUp.z]        
    
    mDefineEndObj = self.defineEndHelper
    mDefineUpObj = self.defineUpHelper
    mDefineStartObj = self.defineStartHelper
    
    self.atUtils('jointRadius_guess',mDefineStartObj.mNode)#...size our jointRadius
    
    
    #Form our vectors
    for k in ['end','rp','up','lever']:
        mHandle = self.getMessageAsMeta("vector{0}Helper".format(k.capitalize()))    
        if k not in ['rp']:
            mHandle.template=True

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
    _size_length = DIST.get_distance_between_points(self.p_position, _end)
    #_size_handle = _size_width * 1.25
    _size_handle = 1.0
    
    if self.jointRadius < .2 / BLOCKSHARE.f_jointRadiusAutoDivisor:
        self.jointRadius = self.atUtils('get_shapeOffset') / BLOCKSHARE.f_jointRadiusAutoDivisor #MATH.average([_size_width,_size_height]) * .2
    
    
    
    self.baseSize = [_size_width,_size_height,_size_length]
    _l_basePos.append(_end)
    log.debug("|{0}| >> baseSize: {1}".format(_str_func, self.baseSize))
    
    #for i,p in enumerate(_l_basePos):
    #    LOC.create(position=p,name="{0}_loc".format(i))
    
    #Hide define stuff ---------------------------------------------
    log.debug("|{0}| >> define stuff...".format(_str_func)+ '-'*40)
    
    mDefineLoftMesh.v = False
    mDefineUpObj.v = False
    mDefineEndObj.v=False
    mDefineStartObj.v = False
    
    #Create temple Null ==================================================================================
    log.debug("|{0}| >> nulls...".format(_str_func)+ '-'*40)
    
    #mFormNull = self.atUtils('formNull_verify')
    mFormNull = self.UTILS.stateNull_verify(self,'form')
    mNoTransformNull = self.atUtils('noTransformNull_verify','form')
    
    #Our main rigBlock shape ...
    mHandleFactory = self.asHandleFactory()
    
    #Loft List Validation ===============================================================================
    int_handles = self.numShapers
    _loftShape = self.getEnumValueString('loftShape')
    if _loftSetup == 'loftList':
        self.UTILS.verify_loftList(self,int_handles)        
    
    _l_loftShapes =  ATTR.datList_get(_short,'loftList',enum=True) or []
    log.debug("|{0}| >> base loftList: {1}".format(_str_func,_l_loftShapes))        
    if _l_loftShapes:
        if len(_l_loftShapes) < int_handles:
            log.warning("|{0}| >> Not enough shapes in loftList. Padding with loftShape: {1}".format(_str_func,_loftShape))
            while len(_l_loftShapes) < int_handles:
                _l_loftShapes.append(_loftShape)
    else:
        _l_loftShapes = [_loftShape for i in range(int_handles)]
    
    _l_loftShapes = [('loft' + shape[0].capitalize() + ''.join(shape[1:])) for shape in _l_loftShapes]
                     
    log.debug("|{0}| >> loftShapes: {1}".format(_str_func,_l_loftShapes))
    
    #Lever =============================================================================================
    _b_lever = False
    if self.addLeverBase:
        _b_lever = True
        log.debug("|{0}| >> Lever base, generating base value".format(_str_func))
        _mBlockParent = self.p_blockParent

        mDefineLeverObj = self.defineLeverHelper
        _mVectorLeverUp = MATH.get_obj_vector(mDefineLeverObj.mNode,'y+',asEuclid=True)
        mDefineLeverObj.v=False
        
        pos_lever = mDefineLeverObj.p_position
        
        log.debug("|{0}| >> pos_lever: {1} ".format(_str_func,pos_lever))
        #LOC.create(position=pos_lever, name='lever_pos_loc')
    
    #cgmGEN.func_snapShot(vars())
    #return
    
    #Root handles ===========================================================================================
    log.debug("|{0}| >> root handles...".format(_str_func) + '-'*40) 
    md_handles = {'lever':None}
    ml_handles = []
    md_loftHandles = {}
    ml_loftHandles = []
    ml_shapers = []
    ml_midHandles = []
    ml_midLoftHandles = []
    
    log.debug("|{0}| >> loft setup...".format(_str_func))
    
    for i,n in enumerate(['start','end']):
        log.debug("|{0}| >> {1}:{2}...".format(_str_func,i,n)) 
        iUse = 0
        if i:iUse = -1
        
        crv = CURVES.create_fromName('sphere2', [_size_handle,_size_handle,.2* _size_handle], direction = 'y+',baseSize=1)
        mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)        
        #mHandle = mHandleFactory.buildBaseShape('sphere2',baseSize = _size_handle, shapeDirection = 'y+')
        mHandle.p_parent = mFormNull
        
        #mHandle.resetAttrs()
        
        BLOCKUTILS.nameBase_setFromBlock(self,mHandle)#block cgmName (+modifier fold) onto handle
        mHandle.doStore('cgmType','blockHandle')
        mHandle.doStore('cgmNameModifier','form_{}'.format(n))
        
        mHandle.doName()
        
        #Convert to loft curve setup ----------------------------------------------------
        mHandleFactory.setHandle(mHandle.mNode)
        #mHandleFactory = self.asHandleFactory(mHandle.mNode)
        
        mLoftCurve = mHandleFactory.rebuildAsLoftTarget(_l_loftShapes[iUse], 1.0, shapeDirection = 'z+',rebuildHandle = False)
        mc.makeIdentity(mHandle.mNode,a=True, s = True)#...must freeze scale once we're back parented and positioned
        
        mHandleFactory.color(mHandle.mNode)            
        mHandle.p_position = _l_basePos[i]
        
        md_handles[n] = mHandle
        ml_handles.append(mHandle)
        
        md_loftHandles[n] = mLoftCurve                
        ml_loftHandles.append(mLoftCurve)
        
        mLoftCurve.p_parent = mFormNull
        mTransformedGroup = mLoftCurve.getMessageAsMeta('transformedGroup')
        if not mTransformedGroup:
            mTransformedGroup = mLoftCurve.doGroup(True,True,asMeta=True,typeModifier = 'transformed',setClass='cgmObject')
        mHandle.doConnectOut('scale', "{0}.scale".format(mTransformedGroup.mNode))
        mc.pointConstraint(mHandle.mNode,mTransformedGroup.mNode,maintainOffset=False)
        #mc.scaleConstraint(mHandle.mNode,mTransformedGroup.mNode,maintainOffset=True)
        mHandleFactory.color(mLoftCurve.mNode)            
        
        mBaseAttachGroup = mHandle.doGroup(True,True, asMeta=True,typeModifier = 'attach')
    
    #Constrain the define end to the end of the form handles
    mc.pointConstraint(md_handles['end'].mNode,mDefineEndObj.mNode,maintainOffset=False)
    #mc.scaleConstraint(md_handles['end'].mNode,mDefineEndObj.mNode,maintainOffset=True)
    
    
    #>> Base Orient Helper ============================================================================
    log.debug("|{0}| >> Base orient helper...".format(_str_func) + '-'*40) 
    
    mHandleFactory = self.asHandleFactory(md_handles['start'].mNode)
    mBaseOrientCurve = mHandleFactory.addOrientHelper(baseSize = _size_width,
                                                      shapeDirection = 'y+',
                                                      setAttrs = {'ty':_size_width})

    BLOCKUTILS.nameBase_setFromBlock(self,mBaseOrientCurve)#block cgmName (+modifier fold) onto handle
    mBaseOrientCurve.doName()
    
    mBaseOrientCurve.p_parent =  mFormNull
    mOrientHelperAimGroup = mBaseOrientCurve.doGroup(True,asMeta=True,typeModifier = 'aim')
    mc.pointConstraint(md_handles['start'].mNode, mOrientHelperAimGroup.mNode )
    _const = mc.aimConstraint(ml_handles[1].mNode, mOrientHelperAimGroup.mNode, maintainOffset = False,
                              aimVector = [0,0,1], upVector = [0,1,0], 
                              worldUpObject = mRootUpHelper.mNode,
                              worldUpType = 'objectrotation', 
                              worldUpVector = [0,1,0])
                              #worldUpType = 'vector',
                              #worldUpVector = [_worldUpVector.x,_worldUpVector.y,_worldUpVector.z])    
    
    
    #Snap the start for the rest of creation until the end
    SNAP.aim_atPoint(md_handles['end'].mNode,md_handles['start'].p_position,
                     'z-',mode='vector',vectorUp=_worldUpVector)         
    
    
    self.connectChildNode(mBaseOrientCurve.mNode,'orientHelper')
    
    mBaseOrientCurve.setAttrFlags(['ry','rx','translate','scale','v'])
    mHandleFactory.color(mBaseOrientCurve.mNode,controlType='sub')
    mc.select(cl=True)

    
    #Lever Handle ===============================================================================
    log.debug("|{0}| >> Lever handle...".format(_str_func) + '-'*40) 
    
    
    if _b_lever:
        crv = CURVES.create_fromName('sphere2', [_size_width,_size_width,.2* _size_width], direction = 'y+',baseSize=1)
        mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)       
        
        
        #crv = CURVES.create_fromName('sphere2', _size_width, direction = 'y+',baseSize=1)
        #mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
        md_handles['lever'] = mHandle
        BLOCKUTILS.nameBase_setFromBlock(self,mHandle)#block cgmName (+modifier fold) onto handle
        mHandle.doStore('cgmType','blockHandle')
        mHandle.doStore('cgmNameModifier',"form_lever".format(i+1))
        mHandle.doName()                
        
        _short = mHandle.mNode
        mHandle.p_parent = mFormNull
        mHandle.resetAttrs()
        mHandle.p_position = pos_lever
        
        mHandleFactory.setHandle(mHandle.mNode)
        _leverBaseShape = self.getEnumValueString('loftShapeStart')
        _leverShape = ('loft' + _leverBaseShape[0].capitalize() + ''.join(_leverBaseShape[1:]))
        mLeverLoftCurve = mHandleFactory.rebuildAsLoftTarget(_leverShape,#_loftShape,
                                                             1.0,
                                                             shapeDirection = 'z+',rebuildHandle = False)
        #mc.makeIdentity(mHandle.mNode,a=True, s = True)#...must freeze scale once we're back parented and positioned
    
        mGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'master')
        mHandleFactory = self.asHandleFactory(mHandle.mNode)
    
        CORERIG.colorControl(mHandle.mNode,_side,'main',transparent = True)
        CORERIG.colorControl(mLeverLoftCurve.mNode,_side,'main',transparent = True)
        
        SNAP.aim(mGroup.mNode, self.mNode,vectorUp=_mVectorLeverUp,mode='vector')
        
        
        mc.parentConstraint(mHandle.mNode, mDefineLeverObj.mNode, maintainOffset = False)
        self.connectChildNode(mHandle.mNode,'formLeverHandle')      
        
        """
        mc.aimConstraint(md_handles['start'].mNode, mGroup.mNode, maintainOffset = False,
                         aimVector = [0,0,1], upVector = [0,1,0], 
                         worldUpObject = mDefineLeverObj.mNode,
                         worldUpType = 'objectrotation', 
                         worldUpVector = [0,1,0])"""
    
    
    
    if self.numShapers > 2:
        log.debug("|{0}| >> more handles necessary...".format(_str_func)) 
        #Mid Track curve ============================================================================
        log.debug("|{0}| >> TrackCrv...".format(_str_func)) 
        _midTrackResult = CORERIG.create_at([mObj.mNode for mObj in ml_handles],'linearTrack',
                                            baseName='midTrack')
        
        _midTrackCurve = _midTrackResult[0]
        mMidTrackCurve = cgmMeta.validateObjArg(_midTrackCurve,'cgmObject')
        mMidTrackCurve.rename(self.cgmName + 'midHandlesTrack_crv')
        mMidTrackCurve.parent = mNoTransformNull
        
        for s in _midTrackResult[1]:
            ATTR.set(s[1],'visibility',False)
    
        #>>> mid main handles =====================================================================
        l_scales = []
        for mHandle in ml_handles:
            l_scales.append(mHandle.scale)
            mHandle.scale = 1,1,1
    
        _l_posMid = CURVES.returnSplitCurveList(mMidTrackCurve.mNode,self.numShapers,markPoints = False)
        #_l_pos = [ DIST.get_pos_by_vec_dist(_pos_start, _vec, (_offsetDist * i)) for i in range(self.numControls-1)] + [_pos_end]
    
    
        #Sub handles... -----------------------------------------------------------------------------------
        log.debug("|{0}| >> Mid Handle creation...".format(_str_func))
        ml_aimGroups = []

        for i,p in enumerate(_l_posMid[1:-1]):
            log.debug("|{0}| >> mid handle cnt: {1} | p: {2}".format(_str_func,i,p))
            crv = CURVES.create_fromName('sphere2', [_size_handle,_size_handle,.2* _size_handle], direction = 'y+',baseSize=1)
            
            #crv = CURVES.create_fromName('sphere2', _size_handle, direction = 'y+')
            mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
            
            BLOCKUTILS.nameBase_setFromBlock(self,mHandle)#block cgmName (+modifier fold) onto handle
            mHandle.doStore('cgmType','blockHandle')
            mHandle.doStore('cgmNameModifier',"form_{0}".format(i+1))
            mHandle.doName()                
            
            _short = mHandle.mNode
            ml_midHandles.append(mHandle)
            mHandle.p_position = p

            mHandle.p_parent = mFormNull
            #mHandle.resetAttrs()
            
            mHandleFactory.setHandle(mHandle.mNode)
            mLoftCurve = mHandleFactory.rebuildAsLoftTarget(_l_loftShapes[i+1],
                                                            1.0,
                                                            shapeDirection = 'z+',rebuildHandle = False)
            mc.makeIdentity(mHandle.mNode,a=True, s = True)#...must freeze scale once we're back parented and positioned
            ml_midLoftHandles.append(mLoftCurve)
            
            mTransformedGroup = mHandle.getMessageAsMeta('transformedGroup')
            if not mTransformedGroup:
                mTransformedGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'transformed')
            #mGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'master')
            #mAimGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'aim')
            
            
            _vList = DIST.get_normalizedWeightsByDistance(mTransformedGroup.mNode,
                                                          [ml_handles[0].mNode,ml_handles[-1].mNode])

            #_scale = mc.scaleConstraint([ml_handles[0].mNode,ml_handles[-1].mNode],
            #                            mTransformedGroup.mNode,maintainOffset = False)
    
            BLOCKSHAPES.attachToCurve(mHandle, mMidTrackCurve, parentTo = mNoTransformNull, trackLink='transformedGroup')
            #_res_attach = RIGCONSTRAINT.attach_toShape(mTransformedGroup.mNode, mMidTrackCurve.mNode, 'conPoint')
            #TRANS.parent_set(_res_attach[0], mNoTransformNull.mNode)
            
            mTransformedGroup.resetAttrs('rotate')
            
            
            mLoftCurve.p_parent = mFormNull
            mLoftTransformedGroup = mLoftCurve.getMessageAsMeta('transformedGroup')
            if not mLoftTransformedGroup:
                mLoftTransformedGroup = mLoftCurve.doGroup(True,asMeta=True,typeModifier = 'transformed')
                
            #mTransformedGroup = mLoftCurve.doGroup(True,True,asMeta=True,typeModifier = 'transformed')
            #mHandle.doConnectOut('scale', "{0}.scale".format(mScaleGroup.mNode))
            mc.scaleConstraint(mHandle.mNode,
                               mLoftTransformedGroup.mNode,maintainOffset = False)                
            mc.pointConstraint(mHandle.mNode,mLoftTransformedGroup.mNode,maintainOffset=False)
            
            
            #for c in [_scale]:
                #CONSTRAINT.set_weightsByDistance(c[0],_vList)
    
            mHandleFactory = self.asHandleFactory(mHandle.mNode)
    
            CORERIG.colorControl(mHandle.mNode,_side,'main',transparent = True)
            CORERIG.colorControl(mLoftCurve.mNode,_side,'main',transparent = True)
            
        #Push scale back...
        for i,mHandle in enumerate(ml_handles):
            mHandle.scale = l_scales[i]

        
        #AimEndHandle ============================================================================
        #mAimGroup = md_handles['end'].doGroup(True, asMeta=True,typeModifier = 'aim')
        
        ##...not doing this now...
        
        """
        _const = mc.aimConstraint(self.mNode, md_handles['end'].mNode, maintainOffset = False,
                                  aimVector = [0,0,-1], upVector = [0,1,0], 
                                  worldUpObject = mBaseOrientCurve.mNode,
                                  worldUpType = 'objectrotation', 
                                  worldUpVector = [0,1,0])"""
        
        #cgmMeta.cgmNode(_const[0]).doConnectIn('worldUpVector','{0}.baseUp'.format(self.mNode))
        
        
        #AimStartHandle ============================================================================
        log.debug("|{0}| >> Aim main handles...".format(_str_func)) 
        #if self.shapersAim:
        mGroup =  md_handles['start'].doGroup(True,True,asMeta=True,typeModifier = 'aim')            
        _const = mc.aimConstraint(md_handles['end'].mNode, mGroup.mNode,
                                    maintainOffset = False,
                                    aimVector = [0,0,1],
                                    upVector = [0,1,0], 
                                    worldUpObject = mRootUpHelper.mNode,
                                    worldUpType = 'objectrotation', 
                                    worldUpVector = [0,1,0])
        
        
        
        
        #Main Track curve ============================================================================
        ml_handles_chain = [ml_handles[0]] + ml_midHandles + [ml_handles[-1]]
        
        log.debug("|{0}| >> Main TrackCrv...".format(_str_func)) 
        _mainTrackResult = CORERIG.create_at([mObj.mNode for mObj in ml_handles_chain],'linearTrack',
                                            baseName='mainTrack')
    
        mMainTrackCurve = cgmMeta.validateObjArg(_mainTrackResult[0],'cgmObject')
        mMainTrackCurve.rename(self.cgmName + 'mainHandlesTrack_crv')
        mMainTrackCurve.parent = mNoTransformNull
        
        for s in _mainTrackResult[1]:
            ATTR.set(s[1],'visibility',False)            
    else:
        ml_handles_chain = copy.copy(ml_handles)
        
    
    #>>> Aim Main loft curves ================================================================== 
    log.debug("|{0}| >> Aim main loft curves...".format(_str_func)) 
    
    if _b_lever:
        ml_handles_chain.insert(0,md_handles['lever'])
        
    mVec_up = mBaseOrientCurve.getAxisVector('y+')
    
    
    
    for i,mHandle in enumerate(ml_handles_chain):
        if mHandle in [md_handles['lever']]:#,md_handles['end']
            continue
        
        mLoft = mHandle.loftCurve
        _str_handle = mHandle.mNode
        
        mTransformedGroup = mLoft.getMessageAsMeta('transformedGroup')
        if not mTransformedGroup:
            mTransformedGroup = mLoft.doGroup(True,asMeta=True,typeModifier = 'transformed')
        mLoft.visibility = 1
        #mLoft.setAttrFlags(['translate'])
        
        for mShape in mLoft.getShapes(asMeta=True):
            mShape.overrideDisplayType = 0
        
        _worldUpType = 'objectrotation'
        _worldUpBack = 'objectrotation'
        
        #if not i:
        #    mUpObj = mBaseOrientCurve
        #else:
        mUpObj = mHandle
        
        if mHandle == md_handles['lever']:
            _worldUpType = 'vector'
        #elif mHandle == md_handles['start'] and _b_lever:
            #_worldUpBack = 'vector'
            
        _aimBack = None
        _aimForward = None
        _backUpObj = None
        
        if mHandle == ml_handles_chain[0]:
            _aimForward = ml_handles_chain[i+1].mNode
        elif mHandle == ml_handles_chain[-1]:
            if len(ml_handles_chain)>2:
                _aimBack = ml_handles_chain[-2].mNode#md_handles['start'].mNode#ml_handles_chain[].mNode
            else:
                _aimBack = md_handles['start'].mNode
        else:
            _aimForward =  ml_handles_chain[i+1].mNode
            _aimBack  =  ml_handles_chain[i-1].mNode
            
        if _aimBack and md_handles.get('lever'):
            if _aimBack == md_handles.get('lever').mNode:
                _backUpObj = md_handles.get('lever').mNode
            
        if _aimForward and _aimBack is None:
            mc.aimConstraint(_aimForward, mTransformedGroup.mNode, maintainOffset = False,
                             aimVector = [0,0,1], upVector = [0,1,0], 
                             worldUpObject = mUpObj.mNode,
                             worldUpType = _worldUpType, 
                             worldUpVector = [0,1,0])
        elif _aimBack and _aimForward is None:
            mc.aimConstraint(_aimBack, mTransformedGroup.mNode, maintainOffset = False,
                             aimVector = [0,0,-1], upVector = [0,1,0], 
                             worldUpObject = mUpObj.mNode,
                             worldUpType = _worldUpBack, 
                             worldUpVector = [0,1,0])
        else:
            mAimForward = mLoft.doCreateAt()
            mAimForward.p_parent = mHandle
            mAimForward.doStore('cgmName',mHandle)                
            mAimForward.doStore('cgmTypeModifier','forward')
            mAimForward.doStore('cgmType','aimer')
            mAimForward.doName()
            
            mAimBack = mLoft.doCreateAt()
            mAimBack.p_parent = mHandle
            mAimBack.doStore('cgmName',mHandle)                                
            mAimBack.doStore('cgmTypeModifier','back')
            mAimBack.doStore('cgmType','aimer')
            mAimBack.doName()
            
            mc.aimConstraint(_aimForward, mAimForward.mNode, maintainOffset = False,
                             aimVector = [0,0,1], upVector = [0,1,0], 
                             worldUpObject = mHandle.mNode,
                             worldUpType = _worldUpType, 
                             worldUpVector = [0,1,0])
            
            if _backUpObj == None:
                _backUpObj =  ml_handles_chain[i-1].mNode
                
            mc.aimConstraint(_aimBack, mAimBack.mNode, maintainOffset = False,
                             aimVector = [0,0,-1], upVector = [0,1,0], 
                             worldUpObject = _backUpObj,
                             worldUpType = _worldUpType, 
                             worldUpVector = [0,1,0])                
            
            const = mc.orientConstraint([mAimForward.mNode, mAimBack.mNode],
                                        mTransformedGroup.mNode, maintainOffset = False)[0]
            
            ATTR.set(const,'interpType',2)#.shortest...
            
        #...also aim our main handles...
        if mHandle not in [md_handles['end'],md_handles['start']]:
            mHandleAimGroup = mHandle.getMessageAsMeta('transformedGroup')
            if not mHandleAimGroup:
                mHandleAimGroup = mHandle.doGroup(True,asMeta=True,typeModifier = 'transformed')
            
            #SNAP.aim_atPoint(mHandle.mNode,ml_handles_chain[i+1].p_position,vectorUp=mVec_up)
            
            
            if  ml_handles_chain[i-1] == ml_handles_chain[1]:
                mUpObj = mBaseOrientCurve
            else:
                mUpObj = ml_handles_chain[i-1]
                
            mc.aimConstraint(_aimForward, mHandleAimGroup.mNode, maintainOffset = False,
                             aimVector = [0,0,1], upVector = [0,1,0], 
                             worldUpObject = mBaseOrientCurve.mNode,
                             worldUpType = 'objectrotation', 
                             worldUpVector = [0,1,0])
            

        if mHandle == md_handles['lever']:
            pass
            #ATTR.set_standardFlags( mHandle.mNode, ['rotate'])
        elif mHandle in [md_handles['start'],md_handles['end']]:
            _lock = []#['sz']
            
            if _lock:
                ATTR.set_standardFlags( mHandle.mNode, _lock)
            #ATTR.connect('{0}.sy'.format(mHandle.mNode), '{0}.sz'.format(mHandle.mNode))
            
        else:
            pass
            
    
    #ml_shapers = copy.copy(ml_handles_chain)
    #>>> shaper handles =======================================================================
    if self.numSubShapers:
        #Subshaper count -------------------------------------------------------------------------
        l_numSubShapers =  self.datList_get('numSubShapers')
        if not l_numSubShapers:
            l_numSubShapers = [self.numSubShapers for i in range(self.numShapers-1)]
        log.info("|{0}| >> l_numSubShapers: {1}".format(_str_func,l_numSubShapers))         
        
        
        _numSubShapers = self.numSubShapers
        ml_shapers = []
        log.debug("|{0}| >> Sub shaper handles: {1}".format(_str_func,_numSubShapers))
        
        mOrientHelper = mBaseOrientCurve
        
        log.debug("|{0}| >> pairs...".format(_str_func))
        

        ml_handlesToShaper = ml_handles_chain
        ml_shapers = [ml_handlesToShaper[0]]
            
        ml_pairs = LISTS.get_listPairs(ml_handlesToShaper)
        
        
        for i,mPair in enumerate(ml_pairs):
            log.debug(cgmGEN._str_subLine)
            ml_shapersTmp = []
            
            _mStart = mPair[0]
            _mEnd = mPair[1]
            _end = _mEnd.mNode
            log.debug("|{0}| >> pairs: {1} | end: {2}".format(_str_func,i,_end))
            
            _pos_start = _mStart.p_position
            _pos_end = _mEnd.p_position 
            
            _leverLoftAimMode = False
            
            if i == 0 and self.addLeverBase:
                #_numSubShapers = self.numSubShapers
                _leverLoftAimMode = True
            #else:
                #_numSubShapers = self.numSubShapers
            _numSubShapers = l_numSubShapers[i]

            
            _vec = MATH.get_vector_of_two_points(_pos_start, _pos_end)
            _offsetDist = DIST.get_distance_between_points(_pos_start,_pos_end) / (_numSubShapers+1)
            _l_pos_seg = [ DIST.get_pos_by_vec_dist(_pos_start,
                                                    _vec,
                                                    (_offsetDist * ii)) for ii in range(_numSubShapers+1)] + [_pos_end]
        
            _mVectorAim = MATH.get_vector_of_two_points(_pos_start, _pos_end,asEuclid=True)
            #_mVectorUp = _mVectorAim.up()
            
        
            #Linear track curve ----------------------------------------------------------------------
            _linearCurve = mc.curve(d=1,p=[_pos_start,_pos_end])
            mLinearCurve = cgmMeta.validateObjArg(_linearCurve,'cgmObject')
            
        
            l_clusters = []
            #_l_clusterParents = [mStartHandle,mEndHandle]
            for ii,cv in enumerate(mLinearCurve.getComponents('cv')):
                _res = mc.cluster(cv, n = 'seg_{0}_{1}_cluster'.format(mPair[0].p_nameBase,ii))
                mCluster = cgmMeta.asMeta(_res[1])
                #_res[1] = TRANS.parent_set(_res[1], mFormNull)
                mCluster.p_parent = mFormNull
                mc.pointConstraint(mPair[ii].mNode,#getMessage('loftCurve')[0],
                                   mCluster.mNode,maintainOffset=True)
                mCluster.v = 0
                #ATTR.set(_res[1],'v',False)                
                l_clusters.append(_res)
        
        
            mLinearCurve.parent = mNoTransformNull
            mLinearCurve.rename('{0}_seg_{1}_trackCrv'.format(self.p_nameBase, i))
        
        
            #Tmp loft mesh -------------------------------------------------------------------
            #...we're going to duplicate our end curve to get a clean end aimer
            mDupLoft = False
            
            if self.addLeverBase and i == 0:
                log.debug("|{0}| >> lever loft aim | 0".format(_str_func,i,_end))
                
                mDupLoft = mPair[1].loftCurve.doDuplicate(po=False)
                SNAP.aim_atPoint(mDupLoft.mNode,mPair[0].p_position,
                                 'z-',mode='vector',vectorUp=mPair[0].getAxisVector('y+'))
                _l_targets = [mPair[0].loftCurve.mNode, mDupLoft.mNode]
                
            elif self.addLeverBase and i == 1:
                log.debug("|{0}| >> lever loft aim | 1".format(_str_func,i,_end))
                
                mDupLoft = mPair[0].loftCurve.doDuplicate(po=False)
                SNAP.aim_atPoint(mDupLoft.mNode,mPair[1].p_position,
                                 'z+',mode='vector',vectorUp=_worldUpVector)                            
                _l_targets = [mDupLoft.mNode, mPair[1].loftCurve.mNode]
                    
            else:
                _l_targets = [mObj.loftCurve.mNode for mObj in mPair]
                
            log.debug(_l_targets)
            _res_body = mc.loft(_l_targets, o = True, d = 3, po = 0 )
            _str_tmpMesh =_res_body[0]
        
            l_scales_seg = []

            
            #Sub handles... --------------------------------------------------------------------------
            for ii,p in enumerate(_l_pos_seg[1:-1]):
                #mHandle = mHandleFactory.buildBaseShape('circle', _size, shapeDirection = 'y+')
                mHandle = cgmMeta.cgmObject(name = 'form_{0}_sub_{1}'.format(i,ii))
                _short = mHandle.mNode
                ml_handles.append(mHandle)
                mHandle.p_position = p
                if _leverLoftAimMode and not ii:
                    SNAP.aim_atPoint(_short,_l_pos_seg[ii+2],'z+', 'y+', mode='vector',
                                     vectorUp = _mVectorLeverUp)
                else:
                    SNAP.aim_atPoint(_short,_l_pos_seg[ii+2],'z+', 'y+', mode='vector', vectorUp = _mVectorUp)
        
                #...Make our curve
                _d = RAYS.cast(_str_tmpMesh, _short, 'x+')
                #pprint.pprint(_d)
                log.debug("|{0}| >> Casting {1} ...".format(_str_func,_short))
                #cgmGEN.log_info_dict(_d)
                _v = _d['uvs'][_str_tmpMesh][0][0]
                log.info("|{0}| >> v: {1} ...".format(_str_func,_v))
        
                #>>For each v value, make a new curve -----------------------------------------------------------------        
                #duplicateCurve -ch 1 -rn 0 -local 0  "loftedSurface2.u[0.724977270271534]"
                _crv = mc.duplicateCurve("{0}.u[{1}]".format(_str_tmpMesh,_v), ch = 0, rn = 0, local = 0)
                log.debug("|{0}| >> created: {1} ...".format(_str_func,_crv))  
        
                CORERIG.shapeParent_in_place(_short, _crv, False)
        
                #self.copyAttrTo(_baseNameAttrs[1],mHandle.mNode,'cgmName',driven='target')
                BLOCKUTILS.nameBase_setFromBlock(self,mHandle)#block cgmName (+modifier fold) onto handle
                mHandle.doStore('cgmNameModifier','form_{0}_sub_{1}'.format(i,ii))
                mHandle.doStore('cgmType','shapeHandle')
                mHandle.doName()
        
                mHandle.p_parent = mFormNull
        
                mGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'master')
                mGroup.p_parent = mFormNull
        
                _vList = DIST.get_normalizedWeightsByDistance(mGroup.mNode,[mPair[0].mNode,mPair[1].mNode])
        
                
                if _leverLoftAimMode and not ii:
                    upObj = md_handles['lever'].mNode
                else:
                    upObj = _mStart.mNode#mBaseOrientCurve.mNode
                

                
                
                BLOCKSHAPES.attachToCurve(mHandle, mLinearCurve, parentTo = mNoTransformNull, trackLink='masterGroup')
                
                mc.aimConstraint([_end], mGroup.mNode, maintainOffset = False, #skip = 'z',
                                 aimVector = [0,0,1], upVector = [0,1,0],
                                 worldUpObject = upObj,
                                 worldUpType = 'objectrotation', worldUpVector = [0,1,0])
                
                """
                _res_attach = RIGCONSTRAINT.attach_toShape(mGroup.mNode, 
                                                           mLinearCurve.mNode,
                                                           'conPoint')
                TRANS.parent_set(_res_attach[0], mNoTransformNull.mNode)
                """
                _scale = mc.scaleConstraint([mPair[0].mNode,mPair[1].mNode],mGroup.mNode,maintainOffset = False)#Point contraint loc to the object
                
                for c in [_scale]:
                    CONSTRAINT.set_weightsByDistance(c[0],_vList)
        
                #Convert to loft curve setup ----------------------------------------------------
                mHandleFactory = self.asHandleFactory(mHandle.mNode)
                #mHandleFactory.rebuildAsLoftTarget('self', None, shapeDirection = 'z+')
                mHandle.doStore('loftCurve',mHandle)
        
        
                CORERIG.colorControl(mHandle.mNode,_side,'sub',transparent = True)        
                #LOC.create(position = p)
                ml_shapers.append(mHandle)
                ml_shapersTmp.append(mHandle)
            
            
            ml_shapers.append(mPair[1])
            mc.delete(_res_body)
            
            _mStart.msgList_connect('subShapers',[mObj.mNode for mObj in ml_shapersTmp])                    
            
            if mDupLoft:
                mDupLoft.delete()
            
    
    #>>> Connections ====================================================================================
    self.msgList_connect('formHandles',[mObj.mNode for mObj in ml_handles_chain])
    

    

    #>>Loft Mesh =========================================================================================
    ml_loftCurves = []
    if self.numSubShapers:
        targets = [mObj.loftCurve.mNode for mObj in ml_shapers]
        ml_loftCurves = [mObj.loftCurve for mObj in ml_shapers]
        self.msgList_connect('shaperHandles',[mObj.mNode for mObj in ml_shapers])
        
    else:
        targets = [mObj.loftCurve.mNode for mObj in ml_handles_chain]
        ml_loftCurves = [mObj.loftCurve for mObj in ml_handles_chain]
        
 
    
    """
        return {'targets':targets,
                'mPrerigNull' : mFormNull,
                'uAttr':'numControls',
                'uAttr2':'loftSplit',
                'polyType':'bezier',
                'baseName':self.cgmName}"""

    self.atUtils('create_prerigLoftMesh',
                 targets,
                 mFormNull,
                 'numShapers',                     
                 'loftSplit',
                 polyType='bezier',
                 baseName = self.cgmName )
    #for t in targets:
        #ATTR.set(t,'v',0)
    mNoTransformNull.v = False
    #mHandleFactory.color(mMesh.mNode,_side,'sub',transparent=True)
    

    mPivotHelper= False
    #End setup======================================================================================
    if _ikSetup != 'none':
        mEndHandle = ml_handles_chain[-1]
        _shapeEnd = self.getEnumValueString('loftShapeEnd')
        log.debug("|{0}| >> ikSetup. End: {1}".format(_str_func,mEndHandle))
        mHandleFactory.setHandle(mEndHandle.mNode)
        _bankSize = [_size_width,
                     _size_width,
                     _size_width]
        
        bb_endSize = TRANS.bbSize_get(mEndHandle.mNode,True,mode='max')
        
        #Orient our end handle
        _formEndAim = self.getEnumValueString('formEndAim')
        if _formEndAim == 'block':
            mEndHandle.doSnapTo(self.mNode,position=False,rotation=True)
        
        
        
        
        if _ikEnd == 'bank':
            log.debug("|{0}| >> Bank setup".format(_str_func)) 
            mFoot = BLOCKSHAPES.pivotHelper(self,mEndHandle,baseShape = _shapeEnd, baseSize=_size_width,loft=False, mParent = mFormNull)
            mFoot.p_parent = mFormNull
            
            #mHandleFactory.addPivotSetupHelper(baseShape = _shapeEnd, baseSize = _bankSize).p_parent = mFormNull
        elif _ikEnd in ['foot','pad']:
            log.debug("|{0}| >> foot setup".format(_str_func)) 
            mFoot,mFootLoftTop = BLOCKSHAPES.pivotHelper(self,mEndHandle,baseShape = _shapeEnd, baseSize=_size_width,loft=True, mParent = mFormNull)
            mFoot.p_parent = mFormNull
            
        elif _ikEnd == 'proxy':
            log.debug("|{0}| >> proxy setup".format(_str_func)) 
            mProxy = mHandleFactory.addProxyHelper(shapeDirection = 'z+',baseSize=_bankSize)
            mProxy.p_parent = mEndHandle
            
        elif _ikEnd == 'ball':
            log.debug("|{0}| >> ball setup".format(_str_func)) 
            #Enhanced Ball Pivot Setup ========================================================================================
            _size_pivot = _size_width
            _kws = {"baseShape":'squircle', 'l_pivots': ['pivotCenter']}

            mPivot = BLOCKSHAPES.pivotHelper(self,mEndHandle,baseSize=_size_pivot,loft=False, mParent = mFormNull, **_kws)
            mPivot.p_parent = mFormNull
            # mDriverGroup = mEndHandle.doCreateAt(setClass=True)
            # mDriverGroup.rename("Pivot_driver_grp")
            # mDriverGroup.p_parent = mFormNull
            # mGroup = mPivot.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
            # mGroup.p_parent = mDriverGroup
            # mc.scaleConstraint([mEndHandle.mNode],mDriverGroup.mNode, maintainOffset = True)

            self.connectChildNode(mPivot,'pivotHelper')

            #...Make Pivot point
            #...Make Tilt shape
            
            crv = CURVES.create_fromName('arrowsOnBall', direction = 'y+', size = _size_pivot * 2.0)
            mTilt = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
            
            BLOCKSHAPES.color(self, mTilt,controlType='sub')
            
            
            mTilt.doSnapTo(mEndHandle)
            mTilt.p_parent = mPivot
            mTilt.scale = 1,1,1

            
            mTilt.addAttr('cgmName','tilt')
            mTilt.addAttr('cgmType','pivotHelper')            
            mTilt.doName()
            
            mPivot.connectChildNode(mTilt,'pivotTilt')
            self.msgList_append('prerigHandles',mTilt)
            
            #...Make Spin shape
            mSpin = mHandleFactory.buildBaseShape('arrowRotate180_smallest')
            BLOCKSHAPES.color(self, mSpin,controlType='sub')
            
            mSpin.p_parent = mPivot
            mSpin.resetAttrs()
            
            mSpin.rx = 90
            mSpin.rz = 90
            # mSpin.scale = _size_pivot,_size_pivot,_size_pivot
            
            mSpin.addAttr('cgmName','spin')
            mSpin.addAttr('cgmType','pivotHelper')            
            mSpin.doName()                       
            
            mPivot.connectChildNode(mSpin,'pivotSpin')
            self.msgList_append('prerigHandles',mSpin)

            ballCrv = CURVES.create_fromName('sphere', direction = 'y+', size = _size_pivot * 2.0)
            mBall = cgmMeta.validateObjArg(ballCrv, 'cgmObject', setClass=True)
            BLOCKSHAPES.color(self, mBall,controlType='sub')
            mBall.scale = _size_pivot,_size_pivot,_size_pivot
            mBall.doSnapTo(mEndHandle)

            mBall.addAttr('cgmName','ball')
            mBall.addAttr('cgmType','pivotHelper')            
            mBall.doName()
            
            mBall.p_parent = mPivot
            mBall.doName()
            mPivot.connectChildNode(mBall,'pivotBall')
            self.msgList_append('prerigHandles',mBall)
            
        elif _ikEnd == 'wobble':
            log.debug("|{0}| >> wobble setup".format(_str_func)) 
            #Enhanced Wobble Pivot Setup ========================================================================================
            _size_pivot = _size_width
            _kws = {"baseShape":'squircle', 'l_pivots': ['pivotFront','pivotCenter']}

            mPivot = BLOCKSHAPES.pivotHelper(self,mEndHandle,baseSize=_size_pivot,loft=False, mParent = mFormNull, **_kws)
            mPivot.p_parent = mFormNull
            mDriverGroup = mEndHandle.doCreateAt(setClass=True)
            mDriverGroup.rename("Pivot_driver_grp")
            mDriverGroup.p_parent = mFormNull
            mGroup = mPivot.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
            mGroup.p_parent = mDriverGroup
            mc.scaleConstraint([mEndHandle.mNode],mDriverGroup.mNode, maintainOffset = True)

            self.connectChildNode(mPivot,'pivotHelper')

            #...Make Pivot point
            #...Make Tilt shape
            
            crv = CURVES.create_fromName('arrowsOnBall', direction = 'y+', size = _size_pivot * 2.0)
            mTilt = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
            
            BLOCKSHAPES.color(self, mTilt,controlType='sub')
            
            mTilt.scale = 2,2,2
            
            mTilt.doSnapTo(mEndHandle)
            mTilt.p_parent = mFormNull
            
            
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
            mSpin.p_parent = mFormNull
            
            mSpin.addAttr('cgmName','spin')
            mSpin.addAttr('cgmType','pivotHelper')            
            mSpin.doName()                       
            
            mPivot.connectChildNode(mSpin,'pivotSpin')
            self.msgList_append('prerigHandles',mSpin)
            
            pos_proxy = SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
                                                 'axisBox','z+',False)
            
            log.debug("|{0}| >> posProxy: {1}".format(_str_func,pos_proxy))
            mProxy.p_position = pos_proxy
            CORERIG.copy_pivot(mProxy.mNode,mEndHandle.mNode)
            


        if _ikEnd in ['bank','foot','pad','ball','wobble']:
            mPivotHelper = mEndHandle.pivotHelper
            mPivotHelper.doSnapTo(mEndHandle,True,True)

            
            if self.blockProfile in ['arm','finger','thumb']:
                mGroup = mPivotHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
                mc.parentConstraint([mEndHandle.mNode],mGroup.mNode,)
                #mc.scaleConstraint([mEndHandle.mNode],mGroup.mNode,)
                mGroup.dagLock()
            elif _ikEnd in ['bank','ball','wobble']:
                mPivotHelper.p_parent = mFormNull
                mGroup = mPivotHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
                #mc.parentConstraint([mEndHandle.mNode],mGroup.mNode,)
                mc.pointConstraint([mEndHandle.mNode],mGroup.mNode,)
                #mc.scaleConstraint([mEndHandle.mNode],mGroup.mNode,maintainOffset=True)
                #mGroup.dagLock()                    
            else:
                mGroup = mPivotHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
                mc.pointConstraint([mEndHandle.mNode],mGroup.mNode, skip='y')
                mc.orientConstraint([mEndHandle.mNode],mGroup.mNode, skip=['z','x'])
                mGroup.dagLock()

    
    #print.pprint(ml_handles_chain)
    SNAP.aim_atPoint(md_handles['end'].mNode, position=_l_basePos[0], 
                     aimAxis="z-", mode='vector', vectorUp=_mVectorUp)
    
    self.UTILS.form_shapeHandlesToDefineMesh(self,ml_handles_chain)
    
    #Aim end handle ----------------------------------------------------------------------------------- 
    if mPivotHelper:
        ml_handles_chain.append(mPivotHelper)
        if self.blockProfile in ['arm']:
            mPivotHelper.doSnapTo(mEndHandle,True,True)
            _pivotHeight = DIST.get_axisSize(mEndHandle.mNode)[1]
            mPivotHelper.p_position = SNAPCALLS.get_special_pos(mEndHandle.mNode,'axisBox','y-')
        elif self.blockProfile in ['leg crab']:
            mPivotHelper.doSnapTo(mEndHandle,True,True)
            mPivotHelper.rx = 0
            mPivotHelper.p_position = SNAPCALLS.get_special_pos(mEndHandle.mNode,'bb','y-')

        else:
            mPivotHelper.p_position = SNAPCALLS.get_special_pos(mEndHandle.mNode,'bb','y-')

        if _ikEnd in ['ball']:#...snap to end handle
                mBall.doSnapTo(mEndHandle)
                mTilt.p_position = SNAPCALLS.get_special_pos(mEndHandle.mNode,'bb','y+')


    if _b_lever:
        md_handles['lever'].scaleX = md_handles['start'].scaleX
        md_handles['lever'].scaleY = md_handles['start'].scaleY
        md_handles['lever'].scaleZ = md_handles['start'].scaleY
            
    self.blockState = 'form'#...buffer
    
    
    #Controllers...------------------------------------------------------------------------------------------
    self.UTILS.controller_wireHandles(self,ml_handles_chain + ml_loftCurves,'form')
    
    if ml_loftCurves:
        self.UTILS.controller_walkChain(self,ml_handles_chain + ml_loftCurves,'form')
    else:
        self.UTILS.controller_walkChain(self,ml_handles_chain,'form')
        

    return True
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

def get_baseNameAttrs(self):
    _baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'nameList')
    _l_baseNames = ATTR.datList_get(self.mNode, 'nameList')#...get em back
    
    if self.addLeverBase:
        _baseNameAttrs.insert(0,'nameLever')
        _l_baseNames.insert(0,self.nameLever)
    
    return _l_baseNames, _baseNameAttrs
#=============================================================================================================
#>> Prerig
#=============================================================================================================
def uiBuilderMenu(self,parent = None):
    #uiMenu = mc.menuItem( parent = parent, l='Head:', subMenu=True)
    _short = self.p_nameShort
    
    mc.menuItem(en=False,
                label = "LIMB")    
    mc.menuItem(ann = '[{0}] Edit rollCount'.format(_short),
                c = cgmGEN.Callback(uiCall_edit_rollCount,self),
                label = "Edit rollCount")
    mc.menuItem(ann = '[{0}] create joint helpers'.format(_short),
                c = cgmGEN.Callback(create_jointHelpers,self,**{'force':1}),
                label = "Create Joint Helpers")
    
def uiCall_edit_rollCount(self):
    if not self.atUtils('datList_validate',datList='rollCount',
                        count=self.numControls - 1,
                        defaultAttr='numRoll',forceEdit=1):
        return False
    return True

def sanityChecks(self):
    _str_func = 'sanityChecks'
    
    #if self.addLeverEnd:
        #if self.getEnumValueString('buildEnd') != 'end':
            #log.warning(cgmGEN.logString_msg(_str_func,"addLeverEnd and buildEnd off. Turning on"))
            #self.buildEnd = 2

def prerig(self):
    try:
        _str_func = 'prerig'
    
        log.debug("|{0}| >> ...".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        #log.debug("|{0}| >> [{1}] | side: {2}".format(_str_func,_short, _side))
        
        #l_rolls = [self.numRoll for i in xrange(self.numControls-1)]
        #self.datList_connect('rollCount',l_rolls)

        sanityChecks(self)
        
        _short = self.p_nameShort
        _side = self.atUtils('get_side')        
        self.atUtils('module_verify')
        
        if self.numControls < 2:
            result = mc.confirmDialog(title="Shall we continue?",
                                      message= "Limb handles require a numControl of 2. Otherwise \n you should probably do a Handle block",
                                      button=['OK', 'Cancel'],
                                      defaultButton='OK',
                                      cancelButton='Cancel',
                                      dismissString='Cancel')
            
            if result != 'OK':
                log.error("|{0}| >> Cancelled | {1} | {2}.".format(_str_func,_state_target,self))
                return False
            else:
                self.numControls = 2
            
    
        #> Get our stored dat =======================================================================
        mHandleFactory = self.asHandleFactory()
        
        _ikSetup = self.getEnumValueString('ikSetup')
        _ikEnd = self.getEnumValueString('ikEnd')
    
        ml_formHandles = self.msgList_get('formHandles')
        
        #Names... -----------------------------------------------------------------
        int_namesToGet = self.numControls
        _count = self.numControls
        
        idx_end = -1
        
        for a in ['addLeverBase','addBall','addLeverEnd','addToe']:
            if self.getMayaAttr(a):
                log.warning(cgmGEN.logString_msg(_str_func,"Adding to name count for: {0}".format(a)))
                int_namesToGet+=1
                if a in ['addBall','addToe']:
                    idx_end -=1 
                else:
                    _count +=1 
                    
        """
        if self.buildEnd:
            if self.addLeverEnd or self.addBall or self.addToe or _ikEnd in ['bank']:
                pass
            else:
                log.warning(cgmGEN.logString_msg(_str_func,"Adding to name count for buildEnd"))
                int_namesToGet +=1"""
                

        _res = self.atUtils('nameList_validate',int_namesToGet)
        if not _res:
            return _res
        
        _l_baseNames = ATTR.datList_get(self.mNode, 'nameList')#...get em back
        _baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'nameList')        
        
        
        #Names dat OLD.... -----------------------------------------------------------------
        """
        _l_baseNames = ATTR.datList_get(self.mNode, 'nameList')        
        #b_iterNames = False
        if len(_l_baseNames) < len(ml_formHandles):
            log.debug("|{0}| >>  Not enough nameList attrs, need to generate".format(_str_func))
            #b_iterNames = True
            baseName = self.cgmName#_l_baseNames[0]
            _l_baseNamesNEW = []
            for i in range(len(ml_formHandles)):
                _l_baseNamesNEW.append("{0}_{1}".format(baseName,i))
            ATTR.datList_connect(self.mNode,'nameList',_l_baseNamesNEW)
            _l_baseNames = ATTR.datList_get(self.mNode, 'nameList')#...get em back
        _baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'nameList')"""
        
        
            
        #Create some nulls Null  =========================================================================
        mPrerigNull = self.atUtils('stateNull_verify','prerig')
        mNoTransformNull = self.atUtils('noTransformNull_verify','prerig')
    
        #mNoTransformNull = BLOCKUTILS.noTransformNull_verify(self)
        
        #...cog -----------------------------------------------------------------------------
        if self.addCog:
            self.asHandleFactory(ml_formHandles[0]).addCogHelper().p_parent = mPrerigNull
        
        mStartHandle = ml_formHandles[0]    
        mEndHandle = ml_formHandles[-1]    
        mOrientHelper = self.orientHelper

        
        ml_handles = []
        ml_jointHandles = []        
        
        _size = MATH.average(POS.get_bb_size(mStartHandle.mNode,True,'maxFill')) 
        _sizeSub = _size * .33    
        _vec_root_up = mOrientHelper.getAxisVector('y+')
        
        
        #Initial logic=========================================================================================
        log.debug("|{0}| >> Initial Logic...".format(_str_func)) 
        
        _pos_start = mStartHandle.p_position
        _pos_end = mEndHandle.p_position 
        _vec = MATH.get_vector_of_two_points(_pos_start, _pos_end)
        
        _mVectorAim = MATH.get_vector_of_two_points(_pos_start, _pos_end,asEuclid=True)
        _mVectorUp =  self.atUtils('prerig_get_upVector')
        #MATH.get_obj_vector(mOrientHelper.mNode,'y+',asEuclid=True)
        
        #_mVectorUp = _mVectorAim.up()
        _worldUpVector = [_mVectorUp.x,_mVectorUp.y,_mVectorUp.z]
        
        ml_prerigTrackers = [] 
        
        ml_formHandlesCurveTargets = copy.copy(ml_formHandles)
        
        _addedLever = False
        if self.addLeverBase:
            ml_formHandlesCurveTargets.pop(0)
            ml_prerigTrackers.append(ml_formHandles[0])#...add our lever
            _addedLever = True
            _count-=1
            
        #Track curve ============================================================================
        log.debug(cgmGEN.logString_sub(_str_func,'TrackCrv'))
    
        _trackCurve = mc.curve(d=1,p=[mObj.p_position for mObj in ml_formHandlesCurveTargets])
        mTrackCurve = cgmMeta.validateObjArg(_trackCurve,'cgmObject')
        mTrackCurve.rename(self.cgmName + 'prerigTrack_crv')
        mTrackCurve.parent = mNoTransformNull
        
        l_clusters = []
        #_l_clusterParents = [mStartHandle,mEndHandle]
        for i,cv in enumerate(mTrackCurve.getComponents('cv')):
            _res = mc.cluster(cv,
                              n = 'test_{0}_{1}_pre_cluster'.format(ml_formHandlesCurveTargets[i].p_nameBase,i))
            #_res = mc.cluster(cv)
            mCluster = cgmMeta.asMeta(_res[1])
            mCluster.p_parent = ml_formHandlesCurveTargets[i].getMessage('loftCurve')[0]
            mCluster.v = 0
            #TRANS.parent_set( _res[1], ml_formHandlesCurveTargets[i].getMessage('loftCurve')[0])
            l_clusters.append(_res)
            #ATTR.set(_res[1],'visibility',False)
    
        #mc.rebuildCurve(mTrackCurve.mNode, d=3, keepControlPoints=False,ch=1,n="reparamRebuild")
        
        #Count =========================================================
        
        #CURVES.getUSplitList
        _addedEnd = False
        if self.addLeverEnd:
            #_count += 1
            _addedEnd = True
            log.info(cgmGEN.logString_msg(_str_func,'Count | leverEnd add'))            
            
        #elif self.buildEnd and _ikEnd not in ['bank']:
        #    log.info(cgmGEN.logString_msg(_str_func,'Count | end add'))            
        #    _count +=1
            
        #if _addedLever:
            #log.info(cgmGEN.logString_msg(_str_func,'Count | addedLever'))
            #_count -=1
            
        #_count = len(ml_formHandlesCurveTargets)
        if _count < self.numControls:
            log.info(cgmGEN.logString_msg(_str_func,'Count | count less than numControls. Clamping'))            
            _count = MATH.Clamp(_count, self.numControls)
        
        
        #if not self.addBall:
            #if self.buildEnd:
                #log.info(cgmGEN.logString_msg(_str_func,'adding end'))                
                #_count +=1 
            
        log.info(cgmGEN.logString_sub(_str_func,'handle Count: {0}'.format(_count)))
        log.info(cgmGEN.logString_sub(_str_func,'name Count: {0}'.format(int_namesToGet)))
        #HERE JOSH, you need to take one off the count fore the build lever call above
        mPrerigNull.doStore('handleCount',_count)
        #pprint.pprint(ml_formHandlesCurveTargets)
        
        #if len(ml_formHandlesCurveTargets)>=_count:
        #    log.info(cgmGEN.logString_msg(_str_func,'Can use formHandles as targets...'))
        #    _l_pos = [mObj.p_position for mObj in ml_formHandlesCurveTargets[:_count]]
        #else:
        _crvTmp = mc.curve(d=1,p=[mObj.p_position for mObj in ml_formHandlesCurveTargets])
        _l_pos = CURVES.getUSplitList(_crvTmp,_count,markPoints = 0)
        mc.delete(_crvTmp)
            
        for pos in _l_pos:
            ml_prerigTrackers.append(pos)
            
        #_l_pos = [ DIST.get_pos_by_vec_dist(_pos_start, _vec, (_offsetDist * i)) for i in range(self.numControls-1)] + [_pos_end]
    
        #_sizeUse = self.atUtils('get_shapeOffset')
        mDefineEndObj = self.defineEndHelper    
        _size_width = mDefineEndObj.width#...x width        
        _sizeUse1 = _size_width/ 3.0 #self.atUtils('get_shapeOffset')
        _sizeUse2 = self.atUtils('get_shapeOffset') * 2
        _sizeUse = min([_sizeUse1,_sizeUse2])

        #Foot helper ============================================================================
        mFootHelper = False
        if ml_formHandles[-1].getMessage('pivotHelper'):
            log.debug("|{0}| >> footHelper".format(_str_func))
            mFootHelper = ml_formHandles[-1].pivotHelper
            
            if mFootHelper.getMessage('topLoft'):
                f_topLoft = DIST.get_between_points(mFootHelper.p_position,
                                                    mFootHelper.topLoft.p_position)
            elif mFootHelper.getMessage('pivotFront'):
                f_topLoft = DIST.get_bb_size(mFootHelper.pivotFront.mNode,True,'max')
            else:
                f_topLoft = DIST.get_bb_size(mFootHelper.mNode,True,'max')
    
        _ikEnd = self.getEnumValueString('ikEnd')
        ml_noParent = []
        if _ikEnd not in ['bank','ball','wobble']:
            if self.addBall and mFootHelper:
                log.info(cgmGEN.logString_sub(_str_func,'add ball...'))                
                mHelp = mFootHelper.pivotCenter
                #ml_formHandles.append(mHelp)
                ml_prerigTrackers.append(mHelp)
                ml_noParent.append(mHelp)
                
            if self.addToe and mFootHelper and not self.addLeverEnd:
                log.info(cgmGEN.logString_sub(_str_func,'add toe...'))                                
                mHelp = mFootHelper.pivotFront            
                #ml_formHandles.append(mHelp)
                ml_prerigTrackers.append(mHelp)
                ml_noParent.append(mHelp)

        #Finger Tip ============================================================================
        if _ikSetup != 'none' and _ikEnd == 'catInTheHat':#bankTip
            log.debug("|{0}| >> bankTip setup...".format(_str_func))
            mEndHandle = ml_formHandles[-1]
            
            """
            #Make a tip last mesh segment to build our pivot setup from...
            l_curves = []
            mTrans = mEndHandle.doCreateAt()
            mTrans.p_parent = False
            for mObj in ml_formHandles[-2:]:
                #CORERIG.shapeParent_in_place(mTrans.mNode,mObj.loftCurve.mNode)
                l_curves.append(mObj.loftCurve.mNode)
            BUILDUTILS.create_loftMesh(l_curves)"""
            
            
            log.debug("|{0}| >> ikSetup. End: {1}".format(_str_func,mEndHandle))
            mHandleFactory.setHandle(mEndHandle.mNode)
            
            mHandleFactory.addPivotSetupHelper().p_parent = mPrerigNull
                
        l_posUse = []
        for item in ml_prerigTrackers:
            try:l_posUse.append(item.p_position)
            except:l_posUse.append(item)
            
        log.info(cgmGEN.logString_msg(_str_func,'prerigTrackers: '))
        #pprint.pprint(ml_prerigTrackers)
        #pprint.pprint(l_posUse)
        
         
        #Sub handles... ------------------------------------------------------------------------------------
        log.debug("|{0}| >> PreRig Handle creation...".format(_str_func))
        ml_aimGroups = []
        _nameDict = self.getNameDict(ignore=['cgmName','cgmType','cgmNameModifier'])
        #_nameDict['cgmType'] = 'blockHandle'
        mPivotHelper = ml_formHandles[-1].getMessageAsMeta('pivotHelper')
        
        mDefineEndObj = self.defineEndHelper    
        #_size_width = mDefineEndObj.width#...x width
        #_sizeUse1 = _size_width/ 6.0 #self.atUtils('get_shapeOffset')
        #_sizeUse2 = self.atUtils('get_shapeOffset') * 2
        #_sizeUse = min([_sizeUse1,_sizeUse2])
        
        _sizeUse = self.jointRadius
        
        mPivotHelper = ml_formHandles[-1].getMessageAsMeta('pivotHelper')
        _worldAimNow = False
        
        for i,mFormHandle in enumerate(ml_prerigTrackers):
            log.debug("|{0}| >> prerig handle cnt: {1} | {2}".format(_str_func,i,mFormHandle))
            if mFormHandle == mPivotHelper:
                log.debug("|{0}| >> pivotHelper. Skipping".format(_str_func,i))
                continue
            
            pos = l_posUse[i]
            
            try:
                mFormHandle.mNode
                b_curveAttach = False
            except:
                b_curveAttach = True
            
            _lever = False
            if not i and self.addLeverBase:
                _lever = True
            _end = False
            if mFormHandle == ml_prerigTrackers[idx_end]:
                _end = True
                
            if _lever or _end:
                crv = CURVES.create_fromName('axis3d', size = _sizeUse * 2.0)
                mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
                mHandle.addAttr('cgmColorLock',True,lock=True,hidden=True)
                
                if _end:
                    self.connectChildNode(mHandle.mNode,'ikOrientHandle')
                #ml_shapes = mHandle.getShapes(asMeta=1)
                #crv2 = CURVES.create_fromName('sphere', size = _sizeUse * 2.5)
                #CORERIG.override_color(crv2, 'black')
                #SNAP.go(crv2,mHandle.mNode)
                #CORERIG.shapeParent_in_place(mHandle.mNode,crv2,False)
                
            else:
                crv = CURVES.create_fromName('cubeOpen', size = _sizeUse)
                mHandle = cgmMeta.validateObjArg(crv, 'cgmObject', setClass=True)
                BLOCKSHAPES.color(self,mHandle,controlType='sub')
                
            _short = mHandle.mNode
            
            #if b_iterNames:
                #ATTR.copy_to(self.mNode,_baseNameAttrs[0],_short, 'cgmName', driven='target')
                #mHandle.doStore('cgmIterator',i)
            #    mHandle.doStore('cgmName',"{0}_{1}".format(_l_baseNames[0],i))
            #else:
            #no modifier: nameList_i drives cgmName (live connection); with modifier: connection broken, folded value stored
            try:BLOCKUTILS.prerigHandle_nameBase_set(self,mHandle,i)
            except:mHandle.doStore('cgmName','NeedAnotherNameAttr')
            mHandle.doStore('cgmType','preHandle')
            for k,v in list(_nameDict.items()):
                if v:
                    ATTR.copy_to(self.mNode,k,_short, k, driven='target')
                    
            mHandle.doName()
            ml_handles.append(mHandle)
            
            mHandle.p_position = pos
            
            if pos == l_posUse[-1]:
                SNAP.aim_atPoint(mHandle.mNode,l_posUse[i-1], aimAxis='z-',mode = 'vector',vectorUp=_worldUpVector)
            else:
                SNAP.aim_atPoint(mHandle.mNode,l_posUse[i+1], mode = 'vector',vectorUp=_worldUpVector)
            
            
            
            mHandle.p_parent = mPrerigNull
            mGroup = mHandle.doGroup(True,True,asMeta=True,typeModifier = 'master',setClass='cgmObject')
            
            if mFormHandle == ml_prerigTrackers[idx_end] or _worldAimNow:
                if _ikEnd in ['foot','pad','bank','ball','wobble'] and self.blockProfile not in ['arm']:
                    _worldAimNow = True
                    log.debug("|{0}| >> end handle aim: {1}".format(_str_func,mEndHandle))
                    _pivotUp = mPivotHelper.getAxisVector('y+')
                    _pivotAim = mPivotHelper.getAxisVector('z+')
                    
                    #_size_width = mDefineEndObj.width#...x width
                    SNAP.aim_atPoint(mHandle.mNode, DIST.get_pos_by_vec_dist(mHandle.p_position,
                                                                             _pivotAim,#_mVectorUp,
                                                                             mDefineEndObj.length),
                                     mode='vector',vectorUp=_pivotUp)
            
            ml_aimGroups.append(mGroup)
            
            if b_curveAttach:
                _res_attach = RIGCONSTRAINT.attach_toShape(mGroup.mNode, mTrackCurve.mNode, 'conPoint')
                TRANS.parent_set(_res_attach[0], mNoTransformNull.mNode)                
            elif mFormHandle not in ml_noParent:
                mc.parentConstraint(mFormHandle.mNode, mGroup.mNode, maintainOffset=True)
            elif mFootHelper:
                mc.parentConstraint(mFootHelper.mNode, mGroup.mNode, maintainOffset=True)
                
            
            #Convert to loft curve setup ----------------------------------------------------
            mHandleFactory.setHandle(mHandle)
            #ml_jointHandles.append(mHandleFactory.addJointHelper(baseSize = _sizeUse ))
            #CORERIG.colorControl(mHandle.mNode,_side,'sub',transparent = True)
        
            try:mFormHandle.connectChildNode(mHandle.mNode,'prerigHandle')
            except:pass
            
                
        #ml_handles[0].connectChildNode(mOrientHelper.mNode,'orientHelper')      
        
        #This breaks the naming
        #self.UTILS.prerigHandles_getNameDat(self,True)

        #Joint placer loft....
        """
        for i,mObj in enumerate(ml_handles[:-1]):
            mLoft = mObj.jointHelper.loftCurve
            mAimGroup = mLoft.doGroup(True,True,asMeta=True)
            mAimGroup.p_parent = mPrerigNull
            mc.pointConstraint(mObj.jointHelper.mNode,mAimGroup.mNode,maintainOffset=True)
            mc.aimConstraint(ml_handles[i+1].masterGroup.mNode,
                             mAimGroup.mNode,
                             maintainOffset = True, weight = 1,
                             aimVector = [0,0,1],
                             upVector = [0,1,0],
                             worldUpVector = [0,1,0],
                             worldUpObject = mObj.masterGroup.mNode,
                             worldUpType = 'objectRotation' )          
        targets = [mObj.jointHelper.loftCurve.mNode for mObj in ml_handles]
        jointHelpers = [mObj.jointHelper.mNode for mObj in ml_handles]
        ml_jointHelpers = [mObj.jointHelper for mObj in ml_handles]
        
        for mJointHelper in ml_jointHelpers:
            self.doConnectOut('visJointHandle',"{0}.v".format(mJointHelper.mNode))
        """
        #Name Handles...
        for mHandle in ml_handles:
            #Joint Label ---------------------------------------------------------------------------
            #mHandleFactory.addJointLabel(mHandle,mHandle.cgmName)
            BLOCKSHAPES.addJointLabel(self,mHandle,mHandle.cgmName)
            
        #self.msgList_connect('jointHelpers',jointHelpers)
        """
        self.atUtils('create_jointLoft',
                     targets,
                     mPrerigNull,
                     baseCount = self.numRoll * self.numControls,
                     baseName = self.cgmName,
                     simpleMode = True)        
        """
        
        """
        for t in targets:
            ATTR.set(t,'v',0)
            #ATTR.set_standardFlags(t,[v])
        """

        #if self.addScalePivot:
            #mHandleFactory.addScalePivotHelper().p_parent = mPrerigNull      
        
        if self.addLeverBase:
            _idxStart = 1
        else:
            _idxStart = 0
            
        if len(ml_handles)>1:
            if not self.addLeverBase:
                ml_handles[_idxStart].p_position = CURVES.getPercentPointOnCurve(mTrackCurve.mNode, .05)
            else:
                ml_handles[0].p_position = DIST.get_pos_by_linearPct(ml_handles[0].p_position,
                                                                     ml_handles[1].p_position, f=.05)
            
            if not self.addBall and not self.addToe:
                ml_handles[-1].p_position = CURVES.getPercentPointOnCurve(mTrackCurve.mNode, .95)
            
            if self.addToe:
                ml_handles[-1].p_position = DIST.get_pos_by_linearPct(ml_handles[-1].p_position,
                                                                     ml_handles[-2].p_position,
                                                                     f=.2)
                
                ml_handles[-1].p_position = DIST.get_pos_by_axis_dist(ml_handles[-1], 'y+',
                                                                      f_topLoft * .5)
            
            if self.addBall:
                _idx_ball = -1
                if self.addToe:
                    _idx_ball = -2
                    
                if mFootHelper:
                    ml_handles[_idx_ball].p_position = DIST.get_pos_by_axis_dist(ml_handles[_idx_ball],
                                                                                 'y+',
                                                                                 f_topLoft * .5)
                else:
                    ml_handles[_idx_ball].doSnapTo(ml_formHandles[-1])
                
                
        
        #Point Contrain the rpHandle -------------------------------------------------------------------------
        mVectorRP = self.getMessageAsMeta('vectorRpHelper')
        str_vectorRP = mVectorRP.mNode
        ATTR.set_lock(str_vectorRP,'translate',False)
        idx_start,idx_end = get_handleIndices(self)
        
        mc.pointConstraint([ml_handles[idx_start].mNode], str_vectorRP,maintainOffset=False)
        ATTR.set_lock(str_vectorRP,'translate',True)
        
        
        
        #Settings =======================================================================================
        mSettings = BLOCKSHAPES.settings(self,ml_targets = ml_handles,mPrerigNull = mPrerigNull)

        
        self.msgList_connect('prerigHandles', ml_handles)
        
        
        #Controllers...------------------------------------------------------------------------------------------
        #self.UTILS.controller_wireHandles(self,ml_handles + ml_jointHelpers,'prerig')
        self.UTILS.controller_walkChain(self,ml_handles,'prerig')
        #self.UTILS.controller_walkChain(self,ml_jointHelpers,'prerig')
        
        #Close out ==========================================================================================
        mNoTransformNull.v = False
        
        _baseCount = self.prerigNull.handleCount - 1 #self.numControls - 1        
        if self.numControls > 1:
            if not self.atUtils('datList_validate',datList='rollCount',count=_baseCount,defaultAttr='numRoll',forceEdit=0):
                return False          
        
        #cgmGEN.func_snapShot(vars())
        create_jointHelpers(self,force=True)
        
        self.blockState = 'prerig'
        return True
        
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
# Prerig-authored section bezier (segmentType=bezier + ikSplineBezierMode=prerig) ==============================
def _limb_prerig_bezier_sections(mBlock):
    """
    Roll sections that own a prerig-authored bezier. Empty when the mode is off.
    Single source for section eligibility, anchor count and the prerig -> rig section index.

    :returns: list of dicts, in order down the limb
        prerigIdx - start handle index in prerigHandles (rollHelpers_{i}, sectionBezier*_{i})
        rigIdx - rig section index (md_roll, handleJoints, segJoints_{i})
        rolls - roll joint count
        anchors - bezier mains: start, optional mid, end
        hasMid - section gets a mid handle (rig builds controlSegMidIK_{rigIdx})
    """
    if not BEZIERIKBLOCK.block_bezier_prerig_curve_active(mBlock):
        return []
    # A lever base (dag or joint) takes prerig handle 0 and has no rollCount entry; the rig drops it from its sections.
    int_lever = 1 if mBlock.addLeverBase else 0
    int_handles = len(mBlock.msgList_get('prerigHandles') or [])
    b_mid = bool(mBlock.segmentMidIKControl)
    l_res = []
    for i, int_rolls in enumerate(mBlock.datList_get('rollCount') or []):
        int_prerig = i + int_lever
        if not int_rolls or int_prerig + 1 >= int_handles:
            continue
        l_res.append({'prerigIdx': int_prerig,
                      'rigIdx': i,
                      'rolls': int_rolls,
                      'anchors': 3 if b_mid else 2,
                      'hasMid': b_mid})
    return l_res


def _limb_prerig_bezier_section_get(mBlock, section_idx):
    """_limb_prerig_bezier_sections entry for a rig section index, or None when that section has no authored curve."""
    for d_section in _limb_prerig_bezier_sections(mBlock):
        if d_section['rigIdx'] == section_idx:
            return d_section
    return None


def _limb_prerig_bezier_precheck_errors(mBlock):
    """One message per section whose authored curve is missing or no longer fits the block settings."""
    ml_handles = mBlock.msgList_get('prerigHandles')
    l_errors = []
    for d_section in _limb_prerig_bezier_sections(mBlock):
        i = d_section['prerigIdx']
        str_section = 'section {0} ({1} to {2})'.format(
            i, ml_handles[i].p_nameBase, ml_handles[i + 1].p_nameBase)
        mCurve = BEZIERIKBLOCK.block_bezier_prerig_curve(mBlock, i)
        if not mCurve:
            l_errors.append(
                'ikSplineBezierMode prerig | {0} has no prerig bezier curve | Run Create Joint Helpers.'.format(
                    str_section))
            continue
        _mCurve, str_shape = RIGBEZIER.bezier_curve_resolve(mCurve, require_bezier_ik=False)
        int_cvs = len(mc.ls('{0}.cv[*]'.format(str_shape), flatten=True) or [])
        int_expected = (3 * (d_section['anchors'] - 1)) + 1
        if int_cvs != int_expected:
            l_errors.append(
                'ikSplineBezierMode prerig | {0} curve has {1} CVs, settings need {2} (segmentMidIKControl changed?) | '
                'Run Create Joint Helpers. It rebuilds this section straight.'.format(
                    str_section, int_cvs, int_expected))
    return l_errors


def _limb_prerig_bezier_section_sizes(self, mStartHelper, mEndHelper):
    """
    Mid and tangent handle sizes for one roll section, from the form loft curves nearest its two ends.

    Not tied to the jointRadius attr: that is a block setting, not a measure of the shaped form.

    :returns: mid size, tangent size (overall width of each shape)
    """
    ml_formHandles = [mObj for mObj in self.msgList_get('formHandles') or [] if mObj.getMessage('loftCurve')]
    l_radii = []
    for mHelper in [mStartHelper, mEndHelper] if ml_formHandles else []:
        mNearest = min(ml_formHandles, key=lambda mObj: DIST.get_distance_between_points(
            mObj.p_position, mHelper.p_position))
        f_radius = self.atUtils('jointRadius_fromShape', mNearest.getMessageAsMeta('loftCurve'))
        if f_radius:
            l_radii.append(f_radius)
    f_section = sum(l_radii) / len(l_radii) if l_radii else self.atUtils('jointRadius_fromFormSections')
    # f_section is .1 of the form width, so mid is about 25% of that width and tangents about 15%.
    return f_section * 2.5, f_section * 1.5


def _limb_prerig_bezier_section_anchors(
        self, mSectionGrp, d_section, mHandle, mStartHelper, mEndHelper, mEndHandle, f_midSize):
    """
    Bezier anchors for one roll section: start frame, optional mid handle, end frame.

    Frames follow the main joint helpers (the skeleton is built from those, and they can be moved off their
    prerig handles) and aim down the bone. Safe to re-run: existing nodes are kept and re-targeted to new helpers.
    """
    str_section = str(d_section['prerigIdx'])
    # message on the section group: (cgmTypeModifier, name source, point targets, aim target, aim axis)
    l_frames = [('startFrame', 'bezierStart', mHandle, [mStartHelper], mEndHelper, [0, 0, 1])]
    if d_section['hasMid']:
        l_frames.append(('midGroup', 'bezierMid', mHandle, [mStartHelper, mEndHelper], mEndHelper, [0, 0, 1]))
    l_frames.append(('endFrame', 'bezierEnd', mEndHandle, [mEndHelper], mStartHelper, [0, 0, -1]))

    ml_anchors = []
    for str_msg, str_modifier, mNameSource, ml_points, mAim, v_aim in l_frames:
        mFrame = mSectionGrp.getMessageAsMeta(str_msg)
        if not mFrame:
            mFrame = mSectionGrp.doCreateAt('null', setClass='cgmObject')
            # Name from the prerig handle, not the joint helper: helpers are replaced on every re-run.
            mFrame.doCopyNameTagsFromObject(mNameSource.mNode, ignore=['cgmType', 'cgmTypeModifier'])
            mFrame.doStore('cgmTypeModifier', str_modifier)
            mFrame.doStore('cgmType', 'bezierFrame')
            mFrame.doName()
            mFrame.p_parent = mSectionGrp
            mSectionGrp.connectChildNode(mFrame.mNode, str_msg)
        for mConst in mFrame.getConstraintsTo(asMeta=True):
            mConst.delete()
        mc.pointConstraint([mObj.mNode for mObj in ml_points], mFrame.mNode, maintainOffset=False)
        mc.aimConstraint(mAim.mNode, mFrame.mNode, maintainOffset=False,
                         aimVector=v_aim, upVector=[0, 1, 0],
                         worldUpObject=self.orientHelper.mNode,
                         worldUpType='objectrotation', worldUpVector=[0, 1, 0])

        if str_msg != 'midGroup':
            ml_anchors.append(mFrame)
            continue

        mMid = mSectionGrp.getMessageAsMeta('midHandle')
        if not mMid:
            mMid = cgmMeta.validateObjArg(
                CURVES.create_fromName('locatorForm', size=f_midSize), 'cgmObject', setClass=True)
            BLOCKSHAPES.color(self, mMid.mNode, controlType='sub')
            mMid.doCopyNameTagsFromObject(
                mNameSource.mNode, ignore=['cgmType', 'cgmTypeModifier', 'cgmNameModifier'])
            mMid.doStore('cgmNameModifier', 'segMid_{0}'.format(str_section))
            mMid.doStore('cgmType', 'preHandle')
            mMid.doName()
            mMid.p_parent = mFrame
            mMid.resetAttrs(['tx', 'ty', 'tz', 'rx', 'ry', 'rz'])
            mSectionGrp.connectChildNode(mMid.mNode, 'midHandle')
        ml_anchors.append(mMid)
    return ml_anchors


def _limb_prerig_bezier_section_delete(mPrerigNull, section):
    """
    Delete one section's bezier and everything that hangs off it.
    Controllers, motionPath and decomposeMatrix nodes are not in the DAG, so they are removed by name
    rather than left to Maya's clean up of unused nodes.
    """
    l_nodes = []
    for mObj in mPrerigNull.msgList_get('sectionBezierHandles_{0}'.format(section)) or []:
        l_nodes.extend(mObj.getMessage('mController') or [])
    mCurve = mPrerigNull.getMessageAsMeta('sectionBezierCurve_{0}'.format(section))
    if mCurve:
        l_nodes.extend(_limb_prerig_bezier_curve_nodes(mCurve, ['motionPath', 'decomposeMatrix']))
    l_nodes.extend(mPrerigNull.getMessage('sectionBezierGrp_{0}'.format(section)) or [])
    for str_node in l_nodes:
        if mc.objExists(str_node):
            mc.delete(str_node)
    mPrerigNull.msgList_purge('sectionBezierHandles_{0}'.format(section))


def _limb_prerig_bezier_curve_nodes(mCurve, l_types):
    """Nodes of the given types wired directly to a curve's shape (motionPath riders, decomposeMatrix CV drivers)."""
    str_shape = mCurve.getShapes(asMeta=False)[0]
    l_res = []
    for str_type in l_types:
        l_res.extend(mc.listConnections(str_shape, type=str_type) or [])
    return LISTS.get_noDuplicates(l_res)


def _limb_prerig_bezier_sections_verify(self, ml_handles, ml_mainHelpers):
    """
    Make the section beziers match the block settings. Call once the main joint helpers exist, before the rolls.

    - same anchor count: authored shape kept, frames re-targeted to the new main helpers
    - missing or different anchor count: rebuilt straight
    - no longer eligible: deleted

    :returns: dict of prerig section index -> bezier curve meta
    """
    _str_func = '_limb_prerig_bezier_sections_verify'
    mPrerigNull = self.prerigNull
    l_sections = _limb_prerig_bezier_sections(self)
    l_eligible = [d['prerigIdx'] for d in l_sections]

    b_rewalk = False
    for i in mPrerigNull.getSequentialAttrDict('sectionBezierGrp'):
        if i not in l_eligible and mPrerigNull.getMessage('sectionBezierGrp_{0}'.format(i)):
            _limb_prerig_bezier_section_delete(mPrerigNull, i)
            log.info(cgmGEN.logString_msg(_str_func, 'section {0} | deleted | no longer eligible'.format(i)))
            b_rewalk = True

    md_curves = {}
    for d_section in l_sections:
        i = d_section['prerigIdx']
        mSectionGrp = mPrerigNull.getMessageAsMeta('sectionBezierGrp_{0}'.format(i))
        mCurve = BEZIERIKBLOCK.block_bezier_prerig_curve(self, i)
        # One tangent at each end, two at a mid, plus the mid itself.
        int_expected = 5 if d_section['hasMid'] else 2
        int_found = len(mPrerigNull.msgList_get('sectionBezierHandles_{0}'.format(i)) or [])
        b_keep = bool(mSectionGrp and mCurve and int_found == int_expected
                      and mSectionGrp.getMessage('startFrame') and mSectionGrp.getMessage('endFrame'))

        if not b_keep:
            if mSectionGrp:
                str_reason = 'curve or frame missing'
                if int_found != int_expected:
                    str_reason = 'handles {0} != expected {1}'.format(int_found, int_expected)
                log.warning(cgmGEN.logString_msg(
                    _str_func, 'section {0} | {1} | rebuilding straight'.format(i, str_reason)))
            _limb_prerig_bezier_section_delete(mPrerigNull, i)
            mSectionGrp = mPrerigNull.doCreateAt('null', setClass='cgmObject')
            mSectionGrp.rename('{0}_sectionBezier_{1}_grp'.format(self.cgmName, i))
            mSectionGrp.p_parent = mPrerigNull
            mPrerigNull.connectChildNode(mSectionGrp.mNode, 'sectionBezierGrp_{0}'.format(i))

        f_midSize, f_tangentSize = _limb_prerig_bezier_section_sizes(self, ml_mainHelpers[i], ml_mainHelpers[i + 1])
        ml_anchors = _limb_prerig_bezier_section_anchors(
            self, mSectionGrp, d_section, ml_handles[i], ml_mainHelpers[i], ml_mainHelpers[i + 1], ml_handles[i + 1],
            f_midSize)

        if b_keep:
            # Riders of the deleted roll helpers — the curve outlives them.
            l_riders = _limb_prerig_bezier_curve_nodes(mCurve, ['motionPath'])
            if l_riders:
                mc.delete(l_riders)
            log.info(cgmGEN.logString_msg(_str_func, 'section {0} | kept | frames re-targeted'.format(i)))
        else:
            # The shared build makes tangents 5x f_size (Segment / Head pass jointRadius).
            mCurve = BEZIERIKBLOCK.prerig_bezier_curve_build(
                self, ml_anchors, f_tangentSize / 5.0, section=i, mParent=mSectionGrp, pickwalk=False)
            b_rewalk = True
            log.info(cgmGEN.logString_msg(
                _str_func, 'section {0} | built | anchors={1} rolls={2} | size mid={3:.4f} tangent={4:.4f} jointRadius={5:.4f}'.format(
                    i, len(ml_anchors), d_section['rolls'], f_midSize, f_tangentSize, self.jointRadius)))
        md_curves[i] = mCurve

    if b_rewalk:
        # Curve order down the limb: handle, out, mid in, mid, mid out, in, next handle...
        # The frames are not controls, so the prerig handles stand in for the end anchors.
        d_hasMid = {d['prerigIdx']: d['hasMid'] for d in l_sections}
        ml_walk = []
        for i, mHandle in enumerate(ml_handles):
            ml_walk.append(mHandle)
            if i not in d_hasMid:
                continue
            ml_section = mPrerigNull.msgList_get('sectionBezierHandles_{0}'.format(i))
            if d_hasMid[i]:
                ml_section.insert(2, ml_section.pop(0))
            ml_walk.extend(ml_section)
        self.UTILS.controller_walkChain(self, ml_walk, 'prerig')
    return md_curves


def create_jointHelpers(self, force = True):
    #>>Joint placers ================================================================================    
    _str_func = 'create_jointHelpers'
    mPrerigNull = self.prerigNull
    
    #Joint placer aim....
    
    #Clean up
    ml_jointHelpers = self.msgList_get('jointHelpers')
    if not force:
        return True

    
    #If we have existing, we want to save that result so we can try to match those changes 
    _targetCurve = None
 
    if ml_jointHelpers:
        _targetCurve = CORERIG.create_at(None, 'curveLinear',
                                                 l_pos = [mObj.p_position for mObj in ml_jointHelpers])
        for mJointHelper in ml_jointHelpers:
            try:mJointHelper
            except:continue
            bfr = mJointHelper.getMessage('mController')
            if bfr:
                log.warning("Deleting controller: {0}".format(bfr))
                mc.delete(bfr)        

        mc.delete([mObj.mNode for mObj in ml_jointHelpers])
        
    for k in ['jointHelpersGroup','jointHelpersNoTransGroup']:
        old = mPrerigNull.getMessage(k)
        if old:
            log.warning("Deleting old: {0}".format(old))
            mc.delete(old)
    
    old_loft = self.getMessage('jointLoftMesh')
    if old_loft:
        mc.delete(old_loft)
        
    
    ml_handles = self.msgList_get('prerigHandles')
    mNoTrans = self.noTransPrerigNull
    
    #ml_formHandles = self.msgList_get('formHandles')    
    #mStartHandle = ml_formHandles[0]    
    #mEndHandle = ml_formHandles[-1]    
    mOrientHelper = self.orientHelper
    
    _size = self.jointRadius
    
    
    ml_sets = LISTS.get_listPairs(ml_handles)
    
    #Name dat -----------------------------------------------------------------------
    _d_base = self.atBlockUtils('skeleton_getNameDictBase')
    _d_base['cgmType'] = 'jointHandle'
    _l_names = ATTR.datList_get(self.mNode,'nameList')
    
    if len(_l_names) < len(ml_handles):
        log.error("Namelist lengths and handle lengths doesn't match | len {0} != {1}".format(_l_names,len(ml_handles)))
        return False
    
    #Deal with Lever joint or not --------------------------------------------------
    _b_lever = False
    if self.addLeverBase:
        if self.addLeverBase == 1:
            log.debug(cgmGEN.logString_msg(_str_func,'lever Base helper cull'))                
            _l_names = _l_names[1:]
        else:
            log.debug(cgmGEN.logString_msg(_str_func,'lever'))                
            _b_lever = True
    
    
    _rollCounts = ATTR.datList_get(self.mNode,'rollCount')
    log.debug("|{0}| >> rollCount: {1}".format(_str_func,_rollCounts))
    _int_rollStart = 0
    
    if self.addLeverBase:
        _int_rollStart = 1
    _d_rollCounts = {i+_int_rollStart:v for i,v in enumerate(_rollCounts)}
    
    

    
    #Groups ------------------------------------------------------------------------------
    mGroupNoTrans = mNoTrans.doCreateAt('null')
    mGroupNoTrans.rename('jointHelpers_noTransGroup')
    mPrerigNull.connectChildNode(mGroupNoTrans.mNode,'jointHelpersNoTransGroup')
    mGroupNoTrans.p_parent = mNoTrans
    
    mGroup = mPrerigNull.doCreateAt('null')
    mGroup.rename('jointHelpersGroup')
    mPrerigNull.connectChildNode(mGroup.mNode,'jointHelpersGroup')
    mGroup.p_parent = mPrerigNull        
    
    
    ml_mainHelpers = []
    md_helperRolls = {}
    mHandleFactory = self.asHandleFactory()
    md_handleHelper = {}
    ml_jointHelpers = []
    
    #First let's process our main handles =======================================================
    for i,mHandle in enumerate(ml_handles):
        mHandleFactory.setHandle(mHandle)
        
        mJointHelper = mHandleFactory.addJointHelper(baseSize = _size )

        ml_mainHelpers.append(mJointHelper)
        md_helperRolls[mJointHelper] = []
        md_handleHelper[mHandle] = mJointHelper
        self.doConnectOut('visJointHandle',"{0}.v".format(mJointHelper.mNode))
        ATTR.set_standardFlags(mJointHelper.mNode,['v'])
        
    
    
    #Section beziers (segmentType=bezier + ikSplineBezierMode=prerig). Empty dict otherwise.
    md_bezierCurves = _limb_prerig_bezier_sections_verify(self, ml_handles, ml_mainHelpers)
    
    #Let's do the meat ========================================================================
    if self.addLeverBase:
        ml_jointHelpers.append(ml_mainHelpers[0])
    
    d_rolls = {}
    _mVectorUp =  self.atUtils('prerig_get_upVector')
    _worldUpVector = [_mVectorUp.x,_mVectorUp.y,_mVectorUp.z]
    
    for i,mSet in enumerate(ml_sets):
        _roll = _d_rollCounts.get(i)
        if not _roll:
            ml_jointHelpers.append(md_handleHelper[mSet[0]])            
            continue
            
        log.info(cgmGEN.logString_sub(_str_func,"Set: {0}".format(i)))
        mHelperSet = [md_handleHelper[mSet[0]], md_handleHelper[mSet[1]]]
        
        #Make a tracker perset -----------------------------------------------------------------------------
        trackcrv,clusters = CORERIG.create_at([mHelperSet[0].mNode,
                                               mHelperSet[1].mNode],#ml_handleJoints[1]],
                                              'linearTrack',
                                              baseName = '{0}_to_{1}_track'.format(mHelperSet[0].p_nameBase,
                                                                                   mHelperSet[1].p_nameBase))
    
        mTrackCrv = cgmMeta.asMeta(trackcrv)
        mTrackCrv.p_parent = mGroupNoTrans
        mHandleFactory.color(mTrackCrv.mNode, controlType = 'sub')
        
        if _roll == 1:
            l_pcts = [.5]
        else:
            l_pcts = [ii*(1.0/(_roll+1)) for ii in range(_roll+1)] + [1.0]
            l_pcts = l_pcts[1:-1]
        
        #pprint.pprint([l_pcts,_roll])
        
        ml_jointHelpers.append(md_handleHelper[mSet[0]])
        dRoll = mHelperSet[0].getNameDict()
        ml_roll = []
        for ii,pct in enumerate(l_pcts):
            log.info(cgmGEN.logString_sub(_str_func,"idx: {0}".format(i)))            
            #mLoc = cgmMeta.asMeta(LOC.create(position = CURVES.getPercentPointOnCurve(mTrackCrv.mNode, pct),
            #                                 name = "pct_{0}_loc".format(i)))
            
            
            dRoll['cgmNameModifier'] = 'roll'
            dRoll['cgmIterator'] = ii
            
            mJointHelper = BLOCKSHAPES.addJointHelper(self,size = _size, d_nameTags=dRoll)
            
            mJointHelper.p_position = CURVES.getPercentPointOnCurve(mTrackCrv.mNode, pct)
            mJointHelper.p_parent = mGroup
        
            mGroup = mJointHelper.doGroup(True,True,asMeta=True,typeModifier = 'track',setClass='cgmObject')
            
            if md_bezierCurves.get(i):
                BEZIERIKBLOCK.prerig_attach_to_curve_fraction(mJointHelper, md_bezierCurves[i], mGroupNoTrans, pct)
            else:
                res_attach = RIGCONSTRAINT.attach_toShape(mGroup.mNode,mTrackCrv.mNode,'conPoint')
                TRANS.parent_set(res_attach[0],mGroupNoTrans.mNode)
        

            ml_jointHelpers.append(mJointHelper)
            #self.doConnectOut('visJointHandle',"{0}.v".format(mJointHelper.mNode))
            #ATTR.set_standardFlags(mJointHelper.mNode,['v'])            
        
            md_helperRolls[mHelperSet[0]].append(mJointHelper)
            ml_roll.append(mJointHelper)
            
            
            
            
        mPrerigNull.msgList_connect('rollHelpers_{0}'.format(i), ml_roll)
        #pprint.pprint(ml_roll)
            
        #pprint.pprint([md_helperRolls[mHelperSet[0]], mHelperSet])
        _upVector =  MATH.get_obj_vector(mHelperSet[0].mNode,'y+')
        
        if len(md_helperRolls[mHelperSet[0]]) >= 3:
            
            for ii,mJointHelper in enumerate(md_helperRolls[mHelperSet[0]]):
                
                if mJointHelper == md_helperRolls[mHelperSet[0]][-1]:
                    SNAP.aim_atPoint(mJointHelper.trackGroup.mNode,
                                     mHelperSet[1].p_position,
                                     aimAxis='z+',mode = 'vector',vectorUp=_upVector)
                else:
                    SNAP.aim_atPoint(mJointHelper.trackGroup.mNode,
                                     md_helperRolls[mHelperSet[0]][ii+1].p_position,
                                     aimAxis='z+',mode = 'vector',vectorUp=_upVector)
                    
                if _targetCurve and not md_bezierCurves.get(i):#...authored curve places the rolls, not the old helpers
                    mJointHelper.p_position = DIST.get_closest_point(mJointHelper.mNode,_targetCurve,)[0]                
    
    
    #pprint.pprint(ml_jointHelpers)
    #pprint.pprint(md_helperRolls)
    log.info(cgmGEN.logString_sub(_str_func,"Rebuild list"))
    
    for mObj in ml_mainHelpers:
        if mObj not in ml_jointHelpers:
            ml_jointHelpers.append(mObj)
            

    
    #Aim --------------------------------------------------------------------------
    
    log.info(cgmGEN.logString_sub(_str_func,"Aim"))
    
    l_targets = []

    if len(ml_jointHelpers) > 1:
        
        for i,mJointHelper in enumerate(ml_jointHelpers):
            log.info(cgmGEN.logString_sub(_str_func,"idx: {0} | {1}".format(i,mJointHelper)))
            
    
            # Loft curve --------------------------------------------------------------------------------
            mLoftCurve = mJointHelper.loftCurve
            
            if not mLoftCurve.getMessage('aimGroup'):
                mLoftCurve.doGroup(True,asMeta=True,typeModifier = 'aim')
                
            mAimGroup = mLoftCurve.getMessage('aimGroup',asMeta=True)[0]
            
            
            mLoftCurve.v = 0
            
            #if not mJointHelper.getMessage('aimGroup'):
            #    mJointHelper.doGroup(True,asMeta=True,typeModifier = 'aim',setClass='cgmObject')
            #mJointAim = mJointHelper.getMessage('aimGroup',asMeta=True)[0]
                
                
            if mJointHelper == ml_jointHelpers[-1] :
                mc.aimConstraint(ml_jointHelpers[-2].mNode, mAimGroup.mNode, maintainOffset = False,
                                 aimVector = [0,0,-1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode, #skip = 'z',
                                 worldUpType = 'objectrotation', worldUpVector = [0,1,0])
                
                
                """
                if ml_jointHelpers[-2].getMessage('trackGroup'):
                    mTarget = ml_jointHelpers[-2].trackGroup
                else:
                    mTarget = ml_jointHelpers[-2].aimGroup
                    
                mc.aimConstraint(mTarget.mNode, mJointAim.mNode,
                                 maintainOffset = False,
                                 aimVector = [0,0,-1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode, #skip = 'z',
                                 worldUpType = 'objectrotation', worldUpVector = [0,1,0])"""
                
            else:
                mc.aimConstraint(ml_jointHelpers[i+1].mNode, mAimGroup.mNode, maintainOffset = False, #skip = 'z',
                                 aimVector = [0,0,1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode,
                                 worldUpType = 'objectrotation', worldUpVector = [0,1,0])
                
                """
                if ml_jointHelpers[i+1].getMessage('trackGroup'):
                    mTarget = ml_jointHelpers[i+1].trackGroup
                else:
                    mTarget = ml_jointHelpers[i+1]
                    
                mc.aimConstraint(mTarget.mNode, mJointAim.mNode,
                                 maintainOffset = False, #skip = 'z',
                                 aimVector = [0,0,1], upVector = [0,1,0], worldUpObject = mOrientHelper.mNode,
                                 worldUpType = 'objectrotation', worldUpVector = [0,1,0])"""
            
            
            l_targets.append(mLoftCurve.mNode)

    
    for mMain,l in list(md_helperRolls.items()):
        
        for mObj in l:
            mc.orientConstraint(mMain.loftCurve.mNode, mObj.mNode)
            ATTR.set_standardFlags(mObj.mNode,['rotate','v'])
    

        
    self.msgList_connect('jointHelpers',ml_jointHelpers)
    self.atUtils('create_jointLoft',
                 l_targets,
                 mPrerigNull,
                 'numControls',
                 degree = 1,
                 #simpleMode=1,
                 baseName = self.cgmName )
    
    self.UTILS.controller_walkChain(self,ml_jointHelpers,'prerig')
    
    
    if _targetCurve:
        mc.delete(_targetCurve)
        
    
    

    return ml_jointHelpers
    
def prerigDelete(self):
    log.info('prerigDelete...')
    mPrerigNull = self.getMessageAsMeta('prerigNull')
    if mPrerigNull:
        for i in mPrerigNull.getSequentialAttrDict('sectionBezierGrp'):
            _limb_prerig_bezier_section_delete(mPrerigNull, i)
    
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
        

def skeleton_check(self):
    return True

def skeleton_build(self, forceNew = True):
    _short = self.mNode
    _str_func = 'skeleton_build'
    log.debug("|{0}| >>  {1}".format(_str_func,self)+ '-'*80)
    
    ml_joints = []
    
    #Get our roll section count
    #if self.addLeverEnd == 2:
        #_baseCount +=1
                  
    
    mPrerigNull = self.prerigNull
    self.atUtils('module_verify')
    mModule = self.moduleTarget
    if not mModule:
        raise ValueError("No moduleTarget connected")
    mRigNull = mModule.rigNull
    if not mRigNull:
        raise ValueError("No rigNull connected")
    
    ml_formHandles = self.msgList_get('formHandles',asMeta = True)
    if not ml_formHandles:
        raise ValueError("No formHandles connected")
    
    ml_prerigHandles = self.msgList_get('prerigHandles',asMeta = True)
    if not ml_prerigHandles:
        raise ValueError("No prerig connected")
    
    ml_handleHelpers = [mHandle.jointHelper for mHandle in ml_prerigHandles]
    if len(ml_handleHelpers) != len(ml_prerigHandles):
        raise ValueError("Must have matching handleHelper length to prerig.")
    
    ml_handleHelpersRaw = copy.copy(ml_handleHelpers)
        
    ml_jointHelpers = self.msgList_get('jointHelpers',asMeta = True)
    if not ml_jointHelpers:
        raise ValueError("No jointHelpers connected")
    
    #>> If skeletons there, delete ------------------------------------------------------------------- 
    _bfr = mRigNull.msgList_get('moduleJoints',asMeta=True)
    if _bfr:
        log.debug("|{0}| >> Joints detected...".format(_str_func))            
        if forceNew:
            log.debug("|{0}| >> force new...".format(_str_func))                            
            mc.delete([mObj.mNode for mObj in _bfr])
        else:
            return _bfr
    
    #_baseNameAttrs = ATTR.datList_getAttrs(self.mNode,'baseNames')
    
    _d_base = self.atBlockUtils('skeleton_getNameDictBase')
    #_l_names = ATTR.datList_get(self.mNode,'nameList')
    

    #pprint.pprint([_d_base,_l_names,ml_jointHelpers])
    
    #Deal with Lever joint or not --------------------------------------------------
    _b_lever = False
    if self.addLeverBase:
        if self.addLeverBase == 1:
            log.debug(cgmGEN.logString_msg(_str_func,'lever Base helper cull'))                
            ml_handleHelpers = ml_handleHelpers[1:]
        else:
            log.debug(cgmGEN.logString_msg(_str_func,'lever'))                
            _b_lever = True
            
    #Before building things, 
    for i,mJnt in enumerate(ml_handleHelpers[:-1]):
        log.info(cgmGEN.logString_sub(_str_func,"idx: {0}".format(i)))                        
        ml_rollHelpers = mPrerigNull.msgList_get('rollHelpers_{0}'.format(i))
        _expected = self.getMayaAttr('rollCount_{0}'.format(i))
        if _expected and len(ml_rollHelpers) != _expected:
            if self.addLeverBase:
                continue
            return log.error("RollCount of section {0} | len: {1} != expected: {2}. Recreate your joint helpers.".format(i,len(ml_rollHelpers),_expected))
            

    """
    _rollCounts = ATTR.datList_get(self.mNode,'rollCount')
    log.debug("|{0}| >> rollCount: {1}".format(_str_func,_rollCounts))
    _int_rollStart = 0
    if self.addLeverBase == 2:
        _int_rollStart = 1
    _d_rollCounts = {i+_int_rollStart:v for i,v in enumerate(_rollCounts)}
    
    
    if len(_l_names) < len(ml_jointHelpers):
        log.error("Namelist lengths and handle lengths doesn't match | len {0} != {1}".format(_l_names,len(ml_jointHelpers)))
        return False
        """
    _d_base['cgmType'] = 'skinJoint'
    _buildBall = self.addBall
    _buildToe = self.addToe
    _buildLeverEnd = self.addLeverEnd
    
    #Build our handle chain ======================================================
    l_pos = []
    _specialEndHandling = False
    mEndAim = False
    
    if _buildToe == 1:
        ml_handleHelpers.pop(-1)
    if _buildBall == 1:
        ml_handleHelpers.pop(-1)
        
    if _buildBall == 2 or _buildToe == 2 or _buildLeverEnd == 2:
        log.debug(cgmGEN.logString_msg(_str_func,'Special end handling'))
        _specialEndHandling=True
        
    if self.numControls == 2 and self.buildEnd == 0:
        if len(ml_handleHelpers) > 1:
            log.info(cgmGEN.logString_msg(_str_func,' 2 controls | Pulling endJoint'))
            mEndAim = ml_handleHelpers.pop(-1)
            
    b_deleteEnd = False
    if not _specialEndHandling and self.buildEnd != 1:
        if len(ml_handleHelpers) > 1:
            log.info(cgmGEN.logString_msg(_str_func,'no special handling Pulling endJoint'))                            
            #ml_handleHelpers.pop(-1)#...changed from handle helpers
            b_deleteEnd = True

    for mObj in ml_handleHelpers:
        l_pos.append(mObj.p_position)
            
    #pprint.pprint(l_pos)
    mOrientHelper = self.orientHelper
    
    mVecUp = self.atUtils('prerig_get_upVector')
    
    ml_handleJoints = JOINT.build_chain(l_pos, parent=True,
                                        worldUpAxis= mVecUp, orient= True)
    
    _d_orient = {'worldUpAxis':mVecUp,
                 'relativeOrient':False}
    

        
    if len(ml_handleJoints) == 1:
        if mEndAim:
            mJoint = ml_handleJoints[0]
            _vec =  ml_handleHelpers[0].getAxisVector('y+')
            SNAP.aim(mJoint.mNode, mEndAim.mNode, 'z+','y+','vector',
                     _vec)
            JOINT.freezeOrientation(mJoint.mNode)
        else:
            raise ValueError("Josh fix this case")
    else:
        if _b_lever:
            log.debug("|{0}| >> lever...".format(_str_func))            
            ml_handleJoints[1].p_parent = False
            #Lever...
            mLever = ml_handleJoints[0]
            log.debug("|{0}| >> lever helper: {1}".format(_str_func,ml_handleHelpers[0]))                        
            _vec =  ml_handleHelpers[0].getAxisVector('y+')
            log.debug("|{0}| >> lever vector: {1}".format(_str_func,_vec))            
            
            SNAP.aim(mLever.mNode, ml_handleJoints[1].mNode, 'z+','y+','vector',
                     _vec)
            
            JOINT.freezeOrientation(mLever.mNode)
            
            #Rest...
            JOINT.orientChain(ml_handleJoints[1:],
                             **_d_orient)
            ml_handleJoints[1].p_parent = ml_handleJoints[0]
            
        else:
            JOINT.orientChain(ml_handleJoints,
                              **_d_orient)        
    
    if b_deleteEnd:
        ml_handleJoints[-1].delete()
        ml_handleHelpers.pop(-1)
        ml_handleJoints.pop(-1)
        
    ml_joints = []
    d_rolls = {}
    
    def nameJoint(mJnt,mHelper,mNameSource=None):
        #mNameSource: helper whose (already folded) cgmName a roll takes; roll keeps its own cgmNameModifier
        d = mHelper.getNameDict()
        if mNameSource:
            d['cgmName'] = mNameSource.getMayaAttr('cgmName')
        d['cgmType'] = 'skinJoint'
        for t,v in list(d.items()):
            if v not in [False,None]:
                mJnt.doStore(t,v)
        mJnt.doName()
        log.info("|nameJoint| helper cgmName: {0} | block cgmNameModifier: {1} | joint cgmNameModifier: {2} | name: {3}".format(
            d.get('cgmName'), self.getMayaAttr('cgmNameModifier'), mJnt.getMayaAttr('cgmNameModifier'), mJnt.p_nameShort))

    for i,mJnt in enumerate(ml_handleJoints):
        log.info(cgmGEN.logString_sub(_str_func,"idx: {} | {}".format(i,ml_handleHelpers[i])))                        
        nameJoint(mJnt, ml_handleHelpers[i])
        
        ml_joints.append(mJnt)
        _idx = ml_handleHelpersRaw.index(ml_handleHelpers[i])
        ml_rollHelpers = mPrerigNull.msgList_get('rollHelpers_{0}'.format(_idx))
        
        if ml_rollHelpers:
            log.info("|{0}| >> {1} Rolljoints: {2}".format(_str_func,mJnt.mNode,len(ml_rollHelpers)))
           
            mJnt.select()
            ml_rolls = []
            
            for ii,mHelper in enumerate(ml_rollHelpers):
                mRoll = mHelper.doCreateAt('joint')
                nameJoint(mRoll,mHelper,mNameSource=ml_handleHelpers[i])
                
                if  ii:
                    mRoll.p_parent = ml_rolls[-1]
                else:
                    mRoll.p_parent = mJnt
                    
                ml_rolls.append(mRoll)
                ml_joints.append(mRoll)
                
            JOINT.orientChain(ml_rolls,
                             worldUpAxis=mVecUp,
                             relativeOrient=True)
            
            SNAP.aim_atPoint(ml_rolls[-1].mNode,
                             ml_handleJoints[i+1].p_position,
                             aimAxis='z+',mode = 'vector',vectorUp=mVecUp)                
            JOINT.freezeOrientation(ml_rolls[-1].mNode)

            d_rolls[i] = ml_rolls
            
    

    ml_joints[0].parent = False

    #Measured, so joints can differ from jointRadius and its preview: that attr also sizes controls and is left alone
    _radius = self.atUtils('jointRadius_fromFormSections')

    for mJoint in ml_joints:
        mJoint.displayLocalAxis = 1
        mJoint.radius = _radius

    mRigNull.msgList_connect('moduleJoints', ml_joints)
    mPrerigNull.msgList_connect('handleJoints', ml_handleJoints)
    
    for i,l in list(d_rolls.items()):
        mPrerigNull.msgList_connect('rollJoints_{0}'.format(i), l)
        for mJnt in l:
            mJnt.radius = _radius / 2
    self.atBlockUtils('skeleton_connectToParent')
    
    
    #reload(JOINT)
    ml_children = []
    #PivotHelper -------------------------------------------------------------------------------------
    if ml_formHandles[-1].getMessage('pivotHelper'):
        log.debug("|{0}| >> Pivot helper found".format(_str_func))

        if not self.addLeverEnd:
            cnt_lever = 0
            if _b_lever:cnt_lever = 1
            log.debug("|{0}| >> Non quad setup finding end...".format(_str_func))
            _idx = (cnt_lever + self.numControls) - 1
            log.debug("|{0}| >> non quad end: {1}".format(_str_func,_idx))
            try:mEnd = ml_handleJoints[_idx]
            except:mEnd=False
            
            
            if mEnd:
                log.info("|{0}| >> non quad end: {1}".format(_str_func,mEnd))
                idx_end = ml_joints.index(mEnd)
                #ml_children = mEnd.getChildren(asMeta=True)
                ml_childrenToDo = ml_joints[idx_end+1:]
                ml_childrenHelpers = ml_prerigHandles[_idx+1:]
                mFirstChild = None
                #pprint.pprint(ml_childrenToDo)
                #pprint.pprint(ml_childrenHelpers)
                for i,mChild in enumerate(ml_childrenToDo):
                    #print mChild
                    mChild.parent = False
                    mChild.doSnapTo(ml_childrenHelpers[i].jointHelper)
                    JOINT.freezeOrientation(mChild.mNode)
                    
                    #JOINT.orientChain(ml_handleJoints[self.numControls - 1:],
                    #                  worldUpAxis= ml_jointHelpers[-1].getAxisVector('y+') )
                    
                    
                    if i:
                        mChild.p_parent = ml_childrenToDo[i-1]
                    else:
                        mFirstChild = mChild
                        
                mEnd.jointOrient = 0,0,0
                
                if mFirstChild:
                    mFirstChild.p_parent = mEnd
                #if ml_childrenToDo:ml_childrenToDo[0].p_parent = mEnd
                #mChild.parent = mEnd   
    """
    if len(ml_handleJoints) > self.numControls:
        log.debug("|{0}| >> Extra joints, checking last handle".format(_str_func))
        mEnd = ml_handleJoints[self.numControls - 1]
        ml_children = mEnd.getChildren(asMeta=True)
        for mChild in ml_children:
            mChild.parent = False
            
            JOINT.orientChain(ml_handleJoints[self.numControls - 1:],
                              worldUpAxis= ml_formHandles[-1].pivotHelper.getAxisVector('y+') )
            
        mEnd.jointOrient = 0,0,0
        
        for mChild in ml_children:
            mChild.parent = mEnd"""
    
    #End joint fix when not end joint is there...
    
    #End Fixing --------------------------------
    #if len(ml_handleJoints) > self.numControls:
        #log.debug("|{0}| >> Extra joints, checking last handle".format(_str_func))
    
    print(_specialEndHandling)
    if _specialEndHandling or not self.ikOrientEndTo:
        mEndOrient = self.ikOrientHandle
        
        _idx_end = -1
        if _buildToe == 2:
            _idx_end -=1
        if _buildBall == 2:
            _idx_end -=1
        mEnd = ml_handleJoints[_idx_end]
        
        log.debug("|{0}| >> Fixing end: {1}".format(_str_func,mEnd))
        ml_children = mEnd.getChildren(asMeta=True)
        if ml_children:
            ml_children[0].p_parent = False
            
        mEnd.jointOrient = 0,0,0
            
        SNAP.aim_atPoint(mEnd.mNode, DIST.get_pos_by_axis_dist(mEndOrient.mNode,'z+'),mode='vector',
                         vectorUp=mEndOrient.getAxisVector('y+'))
        JOINT.freezeOrientation(mEnd.mNode)
    
    
    if ml_children:
        log.info('Children')
        ml_children[0].p_parent = mEnd
        #JOINT.freezeOrientation(ml_children[0].mNode)
            

                
        
        
        
        
        
    """
    if not self.buildEnd and not self.addLeverEnd:
        mEnd = ml_joints[-1]        
        log.debug("|{0}| >> Fixing end: {1}".format(_str_func,mEnd))
        
        if self.addBall:
            mEnd.doSnapTo(ml_prerigHandles[-1])
        if self.addToe:
            mEnd.doSnapTo(ml_prerigHandles[-1])
            
        JOINT.freezeOrientation(mEnd.mNode)"""
        
    for mJnt in ml_joints:mJnt.rotateOrder = 5
    self.blockState = 'skeleton'#...buffer
    
    return ml_joints

#=============================================================================================================
#>> rig
#=============================================================================================================
#NOTE - self here is a rig Factory....

#d_preferredAngles = {'default':[0,-10, 10]}#In terms of aim up out for orientation relative values, stored left, if right, it will invert
#d_preferredAngles = {'out':10}
d_preferredAngles = {}
d_rotateOrders = {'default':'yxz'}


def _limb_bezier_section_indices_from_rigNull(mRigNull):
    """Roll section indices from handleJoints span (no block / md_roll)."""
    ml_handleJoints = mRigNull.msgList_get('handleJoints') or []
    if len(ml_handleJoints) < 2:
        return []
    return list(range(len(ml_handleJoints) - 1))


def _limb_bezier_section_mains(mRigNull, mBlock, section_idx, int_roll_set_len=0):
    """
    Ordered Bezier segment mains for roll section i:
    handleJoints[i], optional controlSegMidIK_{i}, handleJoints[i+1].
    (segmentType bezier uses rigNull handleJoints — not segmentHandles_{i}.)
    """
    ml_handleJoints = mRigNull.msgList_get('handleJoints') or []
    int_end = section_idx + 1
    if int_end >= len(ml_handleJoints):
        log.warning(
            '_limb_bezier_section_mains | section {0} | handleJoints len {1} — need index {2}'.format(
                section_idx, len(ml_handleJoints), int_end))
        return []
    mStart = ml_handleJoints[section_idx]
    mEnd = ml_handleJoints[int_end]
    ml_mains = [mStart]
    mMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(section_idx))
    if mMid:
        if not mBlock:
            ml_mains.append(mMid)
        elif mBlock.segmentMidIKControl and int_roll_set_len > 2:
            ml_mains.append(mMid)
    ml_mains.append(mEnd)
    return ml_mains


def _limb_bezier_main_slot_key(mMain, ml_bezierMainIK):
    """Slot id per section: base | midN | end (segment handle chain, not module controlIK)."""
    if not ml_bezierMainIK:
        return 'mid0'
    if mMain == ml_bezierMainIK[0]:
        return 'base'
    if mMain == ml_bezierMainIK[-1]:
        return 'end'
    int_mid = 0
    for m in ml_bezierMainIK[1:-1]:
        int_mid += 1
        if m == mMain:
            return 'mid{0}'.format(int_mid)
    return 'mid0'


def _limb_bezier_ik_slot_msglist_attr(str_slot, section_idx):
    """rigNull msgList attr for subs in a main slot on roll section section_idx."""
    str_suffix = '_{0}'.format(section_idx)
    if str_slot == 'base':
        return 'bezierIKSubsBase{0}'.format(str_suffix)
    if str_slot == 'end':
        return 'bezierIKSubsEnd{0}'.format(str_suffix)
    if str_slot.startswith('mid'):
        return 'bezierIKSubs{0}{1}'.format(str_slot.capitalize(), str_suffix)
    return 'bezierIKSubs_{0}{1}'.format(str_slot, str_suffix)


def _limb_bezier_shared_main_role(md_mains_by_section, section_idx, mMain, i_main, ml_mains):
    """
    Shared handleJoints between adjacent roll sections (e.g. elbow).
    shared_end: last main of section — back sub only (forward lives on next section).
    shared_start: first main of section — forward sub only (back was added on prior section).
    """
    if not md_mains_by_section or not ml_mains:
        return None
    if i_main == len(ml_mains) - 1:
        ml_next = md_mains_by_section.get(section_idx + 1) or []
        if ml_next and ml_mains[-1] == ml_next[0] and mMain == ml_mains[-1]:
            return 'shared_end'
    if i_main == 0:
        ml_prev = md_mains_by_section.get(section_idx - 1) or []
        if ml_prev and ml_mains[0] == ml_prev[-1] and mMain == ml_mains[0]:
            return 'shared_start'
    return None


def _limb_bezier_segment_handle_semisphere_size(
        mBlock, offset, scale=1.0, mRigNull=None):
    return BUILDUTILS.segment_handle_cast_semisphere_size(
        mBlock, mRigNull, offset, scale=scale)


def _limb_rig_shapes_bezier_segment_handle_cast(
        self, mObj, mHandleFactory, offset, aim_vector, size_semisphere=None,
        control_type='main', tag_bezier_main=False, cast_origin=None):
    """
    limbSegmentHandle cast (semiSphere lobes) on a transform.

    cast_origin: world start for the rays, default mObj.
    """
    ml_shapes = self.atBuilderUtils(
        'shapes_fromCast',
        targets=mObj,
        offset=offset,
        aimVector=aim_vector,
        mode='limbSegmentHandle',
        size=size_semisphere,
        castOrigin=cast_origin)
    if not ml_shapes:
        return
    CORERIG.shapeParent_in_place(
        mObj.mNode, ml_shapes[0].mNode, False, replaceShapes=True)
    if tag_bezier_main:
        BEZIERIKBLOCK.rig_shapes_bezier_main_ik_type(mObj, mHandleFactory)
    mHandleFactory.color(mObj.mNode, controlType=control_type)
    try:
        ml_shapes[0].delete()
    except Exception:
        pass


def _limb_shapes_limb_segment_cast_spans(self, mObj, str_meshShape, offset):
    """
    Cast spans at mObj — same args as RIGSHAPES.segment_handles /
    shapes_fromCast mode limbSegmentHandle (builder_utils).
    """
    str_orientation = self.d_orientation['str']
    pos_obj = mObj.p_position
    dist_fallback = offset * 5
    md_sides = {}
    for axis in str_orientation:
        md_sides[axis] = {}
        for d in ['+', '-']:
            p = SNAPCALLS.get_special_pos(
                [mObj.mNode, str_meshShape], 'cast', axis + d)
            if not p:
                p = DIST.get_pos_by_axis_dist(
                    mObj.mNode, axis + d, dist_fallback)
            md_sides[axis][d] = DIST.get_distance_between_points(p, pos_obj)

    l_cross = []
    for axis in (str_orientation[1], str_orientation[2]):
        l_cross.append(md_sides[axis]['+'])
        l_cross.append(md_sides[axis]['-'])
    _max = max(l_cross)
    _distCheck = MATH.average([v for v in l_cross if v is not _max]) * 2.0

    def _axis_span(axis, b_filter_cross):
        d_pos = md_sides[axis]['+']
        d_neg = md_sides[axis]['-']
        if b_filter_cross and axis in (str_orientation[1], str_orientation[2]):
            if d_pos > _distCheck:
                d_pos = None
            if d_neg > _distCheck:
                d_neg = None
        l_use = [v for v in (d_pos, d_neg) if v is not None]
        if not l_use:
            return dist_fallback * 2.0
        if len(l_use) == 2:
            return l_use[0] + l_use[1]
        return l_use[0] * 2.0

    mBlock = self.mBlock
    f_aim = (
        mBlock.getMayaAttr('jointRadius') if mBlock.hasAttr('jointRadius') else None)
    if not f_aim:
        f_aim = offset
    f_cross_a = _axis_span(str_orientation[1], True)
    f_cross_b = _axis_span(str_orientation[2], True)
    return {
        str_orientation[0]: f_aim,
        str_orientation[1]: f_cross_a,
        str_orientation[2]: f_cross_b,
    }


def _limb_rig_shapes_bezier_main_cast_box_size(self, mMain, offset=None):
    """Cube [sx,sy,sz] from segment-handle cast (get_castMesh(True), v_offset)."""
    _str_func = '_limb_rig_shapes_bezier_main_cast_box_size'
    offset = offset if offset is not None else getattr(self, 'v_offset', None)
    if not offset:
        offset = self.mPuppet.atUtils('get_shapeOffset')
    mMesh = self.mBlock.atUtils('get_castMesh', True)
    if not mMesh:
        log.warning('|{0}| >> no cast mesh'.format(_str_func))
        return None
    try:
        str_meshShape = mMesh.getShapes()[0]
        md_span = _limb_shapes_limb_segment_cast_spans(
            self, mMain, str_meshShape, offset)
    except Exception as err:
        log.warning('|{0}| >> cast fail {1} | {2}'.format(
            _str_func, mMain.p_nameShort, err))
        return None
    finally:
        try:
            mMesh.delete()
        except Exception:
            pass
    return [md_span['x'], md_span['y'], md_span['z']]


def _limb_rig_shapes_bezier_main_cube_on_handle(
        self, mMain, mFKShape=None, offset=None):
    """Cast-sized cube on main; FK cross fallback if raycast fails."""
    l_size = _limb_rig_shapes_bezier_main_cast_box_size(self, mMain, offset)
    if not l_size and mFKShape:
        f_cross = BEZIERIKBLOCK.rig_shapes_fk_shape_cross_size(mFKShape, 1.0)
        mBlock = self.mBlock
        f_aim = (
            mBlock.getMayaAttr('jointRadius')
            if mBlock.hasAttr('jointRadius') else None)
        if not f_aim:
            f_aim = getattr(self, 'v_offset', None) or 1.0
        _d_orient = self.d_orientation or {}
        str_aim = (_d_orient.get('stringAim') or '{0}+'.format(
            _d_orient.get('str', 'zyx')[0]))[0].lower()
        l_size = [f_cross, f_cross, f_cross]
        l_size[{'x': 0, 'y': 1, 'z': 2}.get(str_aim, 2)] = f_aim
    if not l_size:
        return
    _ik_shape = CURVES.create_fromName(
        'cube', size=l_size, bakeScale=True)
    mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject', setClass=True)
    mIKShape.doSnapTo(mMain)
    CORERIG.shapeParent_in_place(
        mMain.mNode, mIKShape.mNode, False, replaceShapes=True)


def _limb_rig_shapes_bezier_main_segment_handle(
        self, mMain, mHandleFactory, ml_fkShapes, ml_fkCastTargets, offset=0):
    """Bezier main IK cube — segment_handles cast sizing; thin on aim axis."""
    fk_idx = BEZIERIKBLOCK.rig_shapes_closest_fk_shape_idx(
        mMain.p_position, ml_fkCastTargets)
    _limb_rig_shapes_bezier_main_cube_on_handle(
        self, mMain, ml_fkShapes[fk_idx], offset=offset)
    BEZIERIKBLOCK.rig_shapes_bezier_main_ik_type(mMain, mHandleFactory)
    mHandleFactory.color(mMain.mNode, controlType='sub')


def _limb_bezier_sub_control_type(str_name_mod):
    """Forward/back tangent subs both use accent."""
    return 'accent'


def _limb_rig_shapes_bezier_sub_segment_handle(
        self, mSub, mHandleFactory, offset, aim_vector, mBlock, str_name_mod, cast_origin=None):
    """Bezier sub: limbSegmentHandle semiSphere (same radius as main segment cast)."""
    f_size = _limb_bezier_segment_handle_semisphere_size(
        mBlock, offset, 1.0, mRigNull=self.mRigNull)
    _limb_rig_shapes_bezier_segment_handle_cast(
        self, mSub, mHandleFactory, offset, aim_vector,
        size_semisphere=f_size,
        control_type=_limb_bezier_sub_control_type(str_name_mod),
        tag_bezier_main=False,
        cast_origin=cast_origin)


def _limb_rig_shapes_bezier_section(
        self, section_idx, ml_mains, ml_fkShapes, ml_fkCastTargets, mHandleFactory,
        md_mains_by_section=None, offset=0, aim_vector=None, str_meshShape=None):
    """Segment handle shapes on Bezier mains + tertiary segment subs (one roll section)."""
    _str_func = '_limb_rig_shapes_bezier_section'
    mRigNull = self.mRigNull
    mBlock = self.mBlock

    if len(ml_mains) < 2:
        log.warning("|{0}| >> section {1} | need 2+ mains, got {2}".format(
            _str_func, section_idx, len(ml_mains)))
        return

    d_authored = _limb_prerig_bezier_section_get(mBlock, section_idx)
    l_authoredCVs = None
    if d_authored:
        l_authoredCVs = BEZIERIKBLOCK.bezier_prerig_curve_cv_positions(
            mBlock, len(ml_mains), section=d_authored['prerigIdx'])

    ml_subs_all = []
    ml_tracks_all = []
    md_subs_by_slot = {}

    for i, mMain in enumerate(ml_mains):
        str_shared = _limb_bezier_shared_main_role(
            md_mains_by_section, section_idx, mMain, i, ml_mains)
        if str_shared != 'shared_start':
            _limb_rig_shapes_bezier_main_segment_handle(
                self, mMain, mHandleFactory, ml_fkShapes, ml_fkCastTargets,
                offset=offset)

        v_main = mMain.p_position
        l_sub_defs = []
        if str_shared == 'shared_end':
            l_sub_defs.append(('back', ml_mains[i - 1].p_position))
        elif str_shared == 'shared_start':
            l_sub_defs.append(('forward', ml_mains[i + 1].p_position))
        elif i == 0:
            l_sub_defs.append(('forward', ml_mains[i + 1].p_position))
        elif i == len(ml_mains) - 1:
            l_sub_defs.append(('back', ml_mains[i - 1].p_position))
        else:
            l_sub_defs.append(('back', ml_mains[i - 1].p_position))
            l_sub_defs.append(('forward', ml_mains[i + 1].p_position))

        ml_subs = []
        for str_nameMod, v_neighbor in l_sub_defs:
            mSub = mMain.doCreateAt(setClass=True)
            pos_chain = BEZIERIKBLOCK.rig_shapes_bezier_sub_pos(v_main, v_neighbor)
            mSub.p_position = pos_chain
            if l_authoredCVs:
                # rig_segments later moves the sub to this CV: a shape built anywhere else is carried off the mesh.
                # Position only, the sub keeps its main's orientation.
                mSub.p_position = l_authoredCVs[(i * 3) - 1 if str_nameMod == 'back' else (i * 3) + 1]
            mSub.doCopyNameTagsFromObject(
                mMain.mNode,
                ignore=['cgmType', 'cgmTypeModifier', 'cgmNameModifier', 'cgmAlias'])
            mSub.doStore('cgmTypeModifier', 'ikBezierSub')
            mSub.doStore('cgmNameModifier', str_nameMod)
            mSub.doStore('cgmType', 'handle')
            mSub.doName()

            cast_origin = None
            if l_authoredCVs and str_meshShape:
                cast_origin = BEZIERIKBLOCK.rig_shapes_bezier_sub_cast_origin(
                    self, mSub, str_meshShape, pos_chain)

            _limb_rig_shapes_bezier_sub_segment_handle(
                self, mSub, mHandleFactory, offset, aim_vector, mBlock, str_nameMod,
                cast_origin=cast_origin)
            mSub.p_parent = mMain

            mTrackCrv = BEZIERIKBLOCK.rig_shapes_bezier_main_to_sub_track(
                self, mMain, mSub, str_nameMod, mHandleFactory)
            ml_tracks_all.append(mTrackCrv)
            ml_subs.append(mSub)
            ml_subs_all.append(mSub)

        str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
        md_subs_by_slot[str_slot] = ml_subs
        mRigNull.msgList_connect(
            _limb_bezier_ik_slot_msglist_attr(str_slot, section_idx),
            [mObj.mNode for mObj in ml_subs])

    if ml_subs_all:
        mRigNull.msgList_connect(
            'bezierIKSubControls_{0}'.format(section_idx),
            [mObj.mNode for mObj in ml_subs_all])
    if ml_tracks_all:
        mRigNull.msgList_connect(
            'bezierIKTrackCurves_{0}'.format(section_idx),
            [mObj.mNode for mObj in ml_tracks_all])

    self.md_bezierIKSubsBySection[section_idx] = md_subs_by_slot
    self.md_bezierIKSubControlsBySection[section_idx] = ml_subs_all
    self.md_bezierIKTrackCurvesBySection[section_idx] = ml_tracks_all

    log.info(cgmGEN.logString_msg(
        _str_func,
        'section {0} | mains: {1} | subs: {2} | tracks: {3}'.format(
            section_idx, len(ml_mains), len(ml_subs_all), len(ml_tracks_all))))


def _limb_rig_shapes_bezier_segments(
        self, ml_fkShapes, ml_fkCastTargets, mHandleFactory, offset=0, aim_vector=None):
    """All roll sections from md_bezierSegMainsBySection (shoulder–elbow, elbow–wrist, …)."""
    md_mains = getattr(self, 'md_bezierSegMainsBySection', None) or {}
    mBlock = self.mBlock
    mCastMesh = None
    str_meshShape = None
    try:
        # One cast mesh for all sections, only when the bezier is authored in prerig.
        if BEZIERIKBLOCK.block_bezier_prerig_curve_active(mBlock):
            mCastMesh = mBlock.atUtils('get_castMesh', True)
            if mCastMesh:
                str_meshShape = mCastMesh.getShapes()[0]
            else:
                log.warning(cgmGEN.logString_msg(
                    '_limb_rig_shapes_bezier_segments', 'no cast mesh | sub shapes cast from the sub'))

        for section_idx in sorted(md_mains.keys()):
            if section_idx == -1:
                continue
            ml_mains = md_mains.get(section_idx) or []
            _limb_rig_shapes_bezier_section(
                self, section_idx, ml_mains, ml_fkShapes,
                ml_fkCastTargets, mHandleFactory,
                md_mains_by_section=md_mains,
                offset=offset,
                aim_vector=aim_vector,
                str_meshShape=str_meshShape)
    finally:
        if mCastMesh:
            mCastMesh.delete()


def _limb_bezier_unique_mains_from_sections(md_mains_by_section):
    ml_out = []
    _seen = set()
    for section_idx in sorted(md_mains_by_section.keys()):
        if section_idx == -1:
            continue
        for mMain in md_mains_by_section.get(section_idx) or []:
            if not mMain:
                continue
            nid = mMain.mNode
            if nid not in _seen:
                _seen.add(nid)
                ml_out.append(mMain)
    return ml_out


def _limb_bezier_main_blend_parent_index(mMain, mRigNull, md_roll):
    ml_handle = mRigNull.msgList_get('handleJoints') or []
    try:
        return ml_handle.index(mMain)
    except ValueError:
        pass
    if md_roll:
        for i in md_roll:
            if i == -1:
                continue
            mMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
            if mMid and mMid.mNode == mMain.mNode:
                return i
    return None


def _limb_bezier_reinit_session_meta(self):
    """Re-wrap limb bezier session meta after MODULECONTROL.register."""
    import cgm.core.cgm_Meta as cgmMeta

    def _reinit(ml_handles):
        ml_out = []
        for mObj in ml_handles or []:
            if not mObj:
                continue
            mFresh = cgmMeta.reinitializeMetaClass(mObj)
            ml_out.append(mFresh if mFresh else mObj)
        return ml_out

    md_mains = getattr(self, 'md_bezierSegMainsBySection', None) or {}
    self.md_bezierSegMainsBySection = {
        k: _reinit(ml) for k, ml in md_mains.items()}

    md_subs = getattr(self, 'md_bezierIKSubsBySection', None) or {}
    self.md_bezierIKSubsBySection = {
        k: {str_slot: _reinit(ml) for str_slot, ml in (md_slot or {}).items()}
        for k, md_slot in md_subs.items()}

    md_ctrl = getattr(self, 'md_bezierIKSubControlsBySection', None) or {}
    self.md_bezierIKSubControlsBySection = {
        k: _reinit(v) for k, v in md_ctrl.items()}

    md_trk = getattr(self, 'md_bezierIKTrackCurvesBySection', None) or {}
    self.md_bezierIKTrackCurvesBySection = {
        k: _reinit(v) for k, v in md_trk.items()}


def _limb_bezier_md_subs_from_rigNull(mRigNull, section_idx, ml_mains):
    md_subs = {}
    for mMain in ml_mains or []:
        str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
        ml_slot = mRigNull.msgList_get(
            _limb_bezier_ik_slot_msglist_attr(str_slot, section_idx))
        if ml_slot:
            md_subs[str_slot] = ml_slot
    return md_subs


def _limb_bezier_section_pickwalk_one_section(ml_mains, md_subs):
    """Per-section order: base, base_fwd, mid_back, mid, mid_fwd, …, end_back, end."""
    if not ml_mains:
        return []
    ml_out = []
    int_last = len(ml_mains) - 1
    _str_sub_attr = BEZIERIKBLOCK.BEZIER_IK_MAIN_SUB_MSGLIST
    for i, mMain in enumerate(ml_mains):
        str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
        # Copy. md_subs lists are the rig slot data rig_segments snaps and constrains.
        ml_subs = list((md_subs or {}).get(str_slot) or [])
        if not ml_subs:
            ml_subs = list(mMain.msgList_get(_str_sub_attr) or [])
        else:
            ml_on_main = mMain.msgList_get(_str_sub_attr) or []
            if ml_on_main:
                set_long = {m.p_nameLong for m in ml_subs}
                for m in ml_on_main:
                    if m.p_nameLong not in set_long:
                        ml_subs.append(m)
                        set_long.add(m.p_nameLong)
        BEZIERIKBLOCK.bezier_ik_pickwalk_append_main_index(
            ml_out, i, int_last, mMain, ml_subs)
    return ml_out


def _limb_bezier_segment_pickwalk_controls(mRigNull, md_mains_by_section, md_subs_by_section):
    ml_out = []
    _seen = set()
    for section_idx in sorted(md_mains_by_section.keys()):
        if section_idx == -1:
            continue
        ml_mains = md_mains_by_section.get(section_idx) or []
        md_subs = (md_subs_by_section or {}).get(section_idx)
        if not md_subs:
            md_subs = _limb_bezier_md_subs_from_rigNull(mRigNull, section_idx, ml_mains)
        for mObj in _limb_bezier_section_pickwalk_one_section(ml_mains, md_subs):
            if not mObj:
                continue
            nid = mObj.mNode
            if nid not in _seen:
                _seen.add(nid)
                ml_out.append(mObj)
    return ml_out


def _limb_bezier_mains_subs_dat_from_rigNull(self, mRigNull):
    """Rebuild per-section mains/subs from rigNull (puppet reload / controller_verify)."""
    md_mains = dict(getattr(self, 'md_bezierSegMainsBySection', None) or {})
    md_subs = dict(getattr(self, 'md_bezierIKSubsBySection', None) or {})
    mBlock = getattr(self, 'mBlock', None)
    l_sections = _limb_bezier_section_indices_from_rigNull(mRigNull)
    if not l_sections:
        md_roll = getattr(self, 'md_roll', None) or {}
        l_sections = sorted([i for i in md_roll.keys() if i != -1])
    for i in l_sections:
        if not md_mains.get(i):
            int_roll_set_len = 2
            if mRigNull.getMessage('controlSegMidIK_{0}'.format(i)):
                int_roll_set_len = 3
            elif getattr(self, 'md_roll', None) and self.md_roll.get(i):
                int_roll_set_len = len(self.md_roll[i])
            md_mains[i] = _limb_bezier_section_mains(
                mRigNull, mBlock, i, int_roll_set_len)
        if not md_subs.get(i):
            md_slot = _limb_bezier_md_subs_from_rigNull(
                mRigNull, i, md_mains.get(i) or [])
            if md_slot:
                md_subs[i] = md_slot
    return md_mains, md_subs


def _limb_bezier_has_sub_controls(mRigNull, md_roll=None):
    if mRigNull.msgList_get('bezierIKSubControls'):
        return True
    for i in (md_roll or {}):
        if i == -1:
            continue
        if mRigNull.msgList_get('bezierIKSubControls_{0}'.format(i)):
            return True
    return False


def _limb_bezier_connect_control_msglists(self, mRigNull):
    """Pickwalk DAG order on rigNull (controlsSegmentBezier); subs on each main bezierIKSubs."""
    md_mains, md_subs = _limb_bezier_mains_subs_dat_from_rigNull(self, mRigNull)
    if not md_mains:
        return
    for section_idx in sorted(md_mains.keys()):
        if section_idx == -1:
            continue
        ml_mains = md_mains.get(section_idx) or []
        md_slot = (md_subs or {}).get(section_idx) or {}
        BEZIERIKBLOCK.bezier_ik_connect_main_sub_msglists_for_mains(
            ml_mains, md_slot)

    ml_pickwalk = _limb_bezier_segment_pickwalk_controls(
        mRigNull, md_mains, md_subs)
    ml_mains_flat = []
    for _idx in sorted(md_mains.keys()):
        if _idx == -1:
            continue
        ml_mains_flat.extend(md_mains.get(_idx) or [])
    ml_dags = BEZIERIKBLOCK.bezier_ik_filter_pickwalk_dags(
        ml_pickwalk, ml_mains_flat)
    if ml_dags:
        mRigNull.msgList_connect(
            BEZIERIKBLOCK.BEZIER_IK_AGGREGATE_MSGLIST_LIMB,
            [mObj.mNode for mObj in ml_dags])

    set_main_longs = set()
    for section_idx in sorted(md_mains.keys()):
        if section_idx == -1:
            continue
        for mMain in md_mains.get(section_idx) or []:
            if mMain:
                set_main_longs.add(mMain.p_nameLong)
    ml_subs_flat = [
        mObj for mObj in ml_dags if mObj.p_nameLong not in set_main_longs]
    if ml_subs_flat:
        mRigNull.msgList_connect(
            'bezierIKSubControls',
            [mObj.mNode for mObj in ml_subs_flat])


def _limb_rig_controls_bezier_segment(
        self, mRigNull, ml_controlsAll, ml_blend, ml_fkJoints, d_controlSpaces, mPlug_visSub):
    _str_func = '_limb_rig_controls_bezier_segment'
    md_mains = getattr(self, 'md_bezierSegMainsBySection', None) or {}
    ml_mains_unique = _limb_bezier_unique_mains_from_sections(md_mains)
    if not ml_mains_unique:
        log.warning('|{0}| >> no bezier mains in session'.format(_str_func))
        return

    log.debug('|{0}| >> bezier segment mains: {1}'.format(_str_func, len(ml_mains_unique)))

    d_mid_spaces = copy.copy(d_controlSpaces)
    if d_mid_spaces.get('addSpacePivots'):
        d_mid_spaces.pop('addSpacePivots')

    # Subs are doCreateAt children of their main (same frame), so both mirror alike.
    str_mirrorAxis = 'translateX,rotateY,rotateZ'

    md_registered = {}
    for mMain in ml_mains_unique:
        _d = MODULECONTROL.register(
            mMain,
            addDynParentGroup=True,
            mirrorSide=self.d_module['mirrorDirection'],
            mirrorAxis=str_mirrorAxis,
            makeAimable=True,
            **d_mid_spaces)
        mMain = _d['mObj']
        md_registered[mMain.mNode] = mMain

        idx = _limb_bezier_main_blend_parent_index(mMain, mRigNull, self.md_roll)
        if idx is not None:
            if ml_blend:
                mMain.masterGroup.parent = ml_blend[idx]
            elif ml_fkJoints:
                mMain.masterGroup.parent = ml_fkJoints[min(idx, len(ml_fkJoints) - 1)]

        ml_controlsAll.append(mMain)
        ATTR.connect(
            mPlug_visSub.p_combinedShortName,
            '{0}.visibility'.format(mMain.masterGroup.mNode))
        ATTR.set_hidden(mMain.mNode, 'radius', True)

    for section_idx in sorted(md_mains.keys()):
        if section_idx == -1:
            continue
        ml_subs = (
            (getattr(self, 'md_bezierIKSubControlsBySection', None) or {}).get(section_idx)
            or mRigNull.msgList_get('bezierIKSubControls_{0}'.format(section_idx))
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

    _limb_bezier_reinit_session_meta(self)
    mRigNull = self.mRigNull
    for section_idx in sorted((getattr(self, 'md_bezierIKSubsBySection', None) or {}).keys()):
        md_slot = self.md_bezierIKSubsBySection[section_idx]
        for str_slot, ml_subs in (md_slot or {}).items():
            mRigNull.msgList_connect(
                _limb_bezier_ik_slot_msglist_attr(str_slot, section_idx),
                [mObj.mNode for mObj in ml_subs])
    for section_idx, ml_subs in (getattr(self, 'md_bezierIKSubControlsBySection', None) or {}).items():
        if ml_subs:
            mRigNull.msgList_connect(
                'bezierIKSubControls_{0}'.format(section_idx),
                [mObj.mNode for mObj in ml_subs])

    log.debug(cgmGEN._str_subLine)


def _limb_segment_end_back_aimer_world_up_node(
        mBlock, mStableUp, ml_handleJoints, idx_parent):
    """World-up driver for last-segment back aimer aimConstraint (stableEnd upObj vs prior main)."""
    str_mode = 'stableUp'
    if mBlock and mBlock.hasAttr('segmentEndHandleUp'):
        str_mode = mBlock.getEnumValueString('segmentEndHandleUp') or str_mode
    if str_mode == 'last':
        return ml_handleJoints[idx_parent - 1]
    return mStableUp


def _limb_rig_segments_bezier_end_main_follow_root(
        self, section_idx, mParent, ml_handleJoints, ml_blendJoints, mBlock,
        _jointOrientation):
    """
    Last roll section end main followRoot + stableEnd (ribbon last segmentHandle).
    Limb-agnostic: wrist, ankle, etc. — mParent is last rig handleJoints main (culled IK span).
    """
    _str_func = '_limb_rig_segments_bezier_end_main_follow_root'
    if not ml_handleJoints or len(ml_handleJoints) < 2:
        return
    # Rig handleJoints are built from ml_handleTargetsCulled — last main is IK segment end
    # (wrist/ankle). int_handleEndIdx is prerig-relative; do not index culled rig list with it.
    int_end_idx = len(ml_handleJoints) - 1
    mEndMain = ml_handleJoints[int_end_idx]
    if not mParent or mParent != mEndMain:
        if mParent:
            log.warning(cgmGEN.logString_msg(
                _str_func,
                'skip | parent {0} != segment end main {1} (rig handle end idx {2})'.format(
                    mParent.p_nameShort, mEndMain.p_nameShort, int_end_idx)))
        return
    idx_parent = ml_handleJoints.index(mParent)
    mBlendParent = ml_blendJoints[idx_parent]
    mBlendParentsParent = ml_blendJoints[idx_parent - 1]
    _aim_back = ml_handleJoints[idx_parent - 1].p_nameShort

    mFollow = mParent.doCreateAt()
    mFollow.doStore('cgmName', mParent)
    mFollow.doStore('cgmTypeModifier', 'follow')
    mFollow.doStore('cgmType', 'driver')
    mFollow.doName()
    mFollow.p_parent = mBlendParent
    mc.xform(mFollow.mNode, rotateOrder=self.rotateOrder, p=True)
    TRANS.aim(
        mFollow.mNode, _aim_back,
        '{}-'.format(self.d_orientation['str'][0]),
        '{}+'.format(self.d_orientation['str'][1]), 'vector',
        ml_handleJoints[idx_parent - 1].getAxisVector(
            '{}+'.format(self.d_orientation['str'][1])))

    mAimBack = mFollow.doCreateAt()
    mAimBack.p_parent = mBlendParent
    mAimBack.doStore('cgmName', mParent)
    mAimBack.doStore('cgmTypeModifier', 'back')
    mAimBack.doStore('cgmType', 'aimer')
    mAimBack.doName()
    mc.xform(mAimBack.mNode, rotateOrder=self.rotateOrder, p=True)

    mStableUp = mParent.doCreateAt()
    mStableUp.p_parent = mBlendParent.mNode
    mStableUp.doStore('cgmName', mParent)
    mStableUp.doStore('cgmTypeModifier', 'stableEnd')
    mStableUp.doStore('cgmType', 'upObj')
    mStableUp.rotateOrder = 0
    mStableUp.doName()
    mc.orientConstraint(
        mBlendParent.mNode, mStableUp.mNode,
        maintainOffset=True,
        skip=[_jointOrientation[2], _jointOrientation[1]])
    mConstrain = mStableUp.doGroup(True, asMeta=True, typeModifier='orient')
    mStableUp.p_parent = False
    mc.orientConstraint(
        mBlendParentsParent.mNode, mConstrain.mNode, maintainOffset=False)
    mStableUp.p_parent = mConstrain
    mWorldUp = _limb_segment_end_back_aimer_world_up_node(
        mBlock, mStableUp, ml_handleJoints, idx_parent)
    mc.aimConstraint(
        _aim_back, mAimBack.mNode, maintainOffset=False,
        aimVector=[0, 0, -1], upVector=self.v_twistUp,
        worldUpObject=mWorldUp.mNode,
        worldUpType='objectrotation',
        worldUpVector=self.v_twistUp)

    const = mc.orientConstraint(
        [mFollow.mNode, mAimBack.mNode],
        mParent.masterGroup.mNode, maintainOffset=False)[0]
    d_blendReturn = NODEFACTORY.createSingleBlendNetwork(
        [mParent.mNode, 'followRoot_{0}'.format(section_idx)],
        [mParent.mNode, 'resRootFollow_{0}'.format(section_idx)],
        [mParent.mNode, 'resAimFollow_{0}'.format(section_idx)],
        keyable=True)
    targetWeights = mc.orientConstraint(
        const, q=True, weightAliasList=True, maintainOffset=True)
    d_blendReturn['d_result1']['mi_plug'].doConnectOut(
        '%s.%s' % (const, targetWeights[0]))
    d_blendReturn['d_result2']['mi_plug'].doConnectOut(
        '%s.%s' % (const, targetWeights[1]))
    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
    d_blendReturn['d_result2']['mi_plug'].p_hidden = True

    if not self.b_extraHandles and self.b_pivotSetup:
        ATTR.set_default(mParent.mNode, 'followRoot_{0}'.format(section_idx), 1.0)
        ATTR.set(mParent.mNode, 'followRoot_{0}'.format(section_idx), 1.0)


def _limb_bezier_section_mid_span_drivers(mStart, mEnd, ml_mains, md_subs):
    """Start main forward + end main back subs (fallback to mains)."""
    md_subs = md_subs or {}
    str_slot_start = _limb_bezier_main_slot_key(mStart, ml_mains)
    str_slot_end = _limb_bezier_main_slot_key(mEnd, ml_mains)
    _ml_back_s, ml_fwd_s = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
        md_subs.get(str_slot_start, []))
    ml_back_e, _ml_fwd_e = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
        md_subs.get(str_slot_end, []))
    m_fwd = ml_fwd_s[0] if ml_fwd_s else mStart
    m_back = ml_back_e[0] if ml_back_e else mEnd
    return m_fwd, m_back


def _limb_bezier_section_mid_ribbon_joints(ml_drivers):
    """
    Joints for the mid ribbon (jointList ends + skin influences), one per span driver.
    Tangent subs are transforms, so each gets a child joint; a main fallback is already a joint.
    """
    ml_joints = []
    for mDriver in ml_drivers:
        if mDriver.getMayaType() == 'joint':
            ml_joints.append(mDriver)
            continue
        mJnt = mDriver.doCreateAt('joint', setClass='cgmObject')
        mJnt.p_parent = mDriver
        mJnt.rename('{0}_midRibbonDriver'.format(mDriver.p_nameBase))
        mJnt.drawStyle = 2
        ATTR.set(mJnt.mNode, 'radius', 0)
        mDriver.doStore('midRibbonDriver', mJnt.mNode, 'msg')
        ml_joints.append(mJnt)
    return ml_joints


def _limb_bezier_main_forward_driver(
        mMain, ml_mains, md_subs, mRigNull=None, section_idx=None,
        mBlock=None, int_roll_set_len=0, md_mains_by_section=None):
    """
    Forward sub on mMain. Shared elbow (section end main): forward lives on
    the next roll section's base slot.
    """
    md_subs = md_subs or {}
    str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
    _ml_back, ml_fwd = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
        md_subs.get(str_slot, []))
    if ml_fwd:
        return ml_fwd[0]
    if (mRigNull is not None and section_idx is not None and ml_mains
            and mMain == ml_mains[-1]):
        int_next = section_idx + 1
        ml_next_mains = (md_mains_by_section or {}).get(int_next)
        if not ml_next_mains and mBlock is not None:
            ml_next_mains = _limb_bezier_section_mains(
                mRigNull, mBlock, int_next, int_roll_set_len)
        if ml_next_mains and mMain == ml_next_mains[0]:
            md_next = _limb_bezier_md_subs_from_rigNull(
                mRigNull, int_next, ml_next_mains)
            _ml_back_n, ml_fwd_n = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
                md_next.get('base', []))
            if ml_fwd_n:
                return ml_fwd_n[0]
    return mMain


def _limb_bezier_authored_sub_targets(ml_mains, ml_subs_per_main, l_authoredCVs):
    """List of (main, sub, authored CV position) for every tangent sub in one section."""
    l_res = []
    for i, mMain in enumerate(ml_mains):
        ml_back, ml_fwd = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(ml_subs_per_main[i])
        for ml_subs, int_cv in ((ml_back, i * 3 - 1), (ml_fwd, i * 3 + 1)):
            if 0 <= int_cv < len(l_authoredCVs):
                l_res.extend([(mMain, mSub, l_authoredCVs[int_cv]) for mSub in ml_subs])
    return l_res


def _limb_bezier_section_mid_top(mControlMid):
    """Node directly under the mid's masterGroup on the way down to the control (normally its dynParentGroup)."""
    str_master = mControlMid.masterGroup.mNode
    mTop = mControlMid
    mParent = mTop.getParent(asMeta=True)
    while mParent and mParent.mNode != str_master:
        mTop = mParent
        mParent = mTop.getParent(asMeta=True)
    return mTop


def _limb_bezier_section_mid_hold(section_idx, d_rest):
    """
    Put an authored mid back after its follow setup.

    ribbonLive and the tracks only know the section ends, so they pull masterGroup onto their own line.
    masterGroup stays driven; the authored offset goes on one group below it.
    d_rest: from _limb_rig_segments_bezier_section_mid. mControlMid, ml_midSubs, v_authored (mid CV), and
    mTop, v_pos, v_orient, l_positions (mid then subs) recorded before the setup.
    """
    _str_func = '_limb_rig_segments_bezier_section_mid'#...reports for that step
    mControlMid = d_rest['mControlMid']
    ml_midSubs = d_rest['ml_midSubs']
    # The subs hang off the mid, so they show a rotation the mid's own position would hide.
    f_moved = max([
        DIST.get_distance_between_points(v_rest, mObj.p_position)
        for v_rest, mObj in zip(d_rest['l_positions'], [mControlMid] + ml_midSubs)])
    if f_moved > .001:
        mHold = d_rest.get('mHold')
        if not mHold:
            mHold = d_rest['mTop'].doGroup(
                True, True, asMeta=True, typeModifier='bezierHold', setClass='cgmObject')
            d_rest['mHold'] = mHold
        mHold.p_position = d_rest['v_pos']
        mHold.p_orient = d_rest['v_orient']
        log.info(cgmGEN.logString_msg(
            _str_func, 'section {0} | follow setup moved the mid {1:.4f} | offset held on {2}'.format(
                section_idx, f_moved, mHold.p_nameShort)))


def _limb_rig_segments_bezier_section_mid(
        self, section_idx, mRigNull, mBlock, ml_handleJoints, mRoot,
        ml_mains, md_subs, l_authoredCVs=None):
    """
    segmentMidIKSetup after CV wire.
    prntConstraint: start main forward + end main back subs drive mid masterGroup.
    linearTrack / cubicTrack: track on span curve; masterGroup orients to section start-handle forward sub.
    ribbon / ribbonLive: ribbon skinned to joints under the span drivers; drivers still scale masterGroup.
    l_authoredCVs: prerig-authored CV positions.

    :returns: d_rest for _limb_bezier_section_mid_hold when l_authoredCVs is set and a setup was built,
        else None. The caller holds the mid on its CV after followRoot.
    """
    _str_func = '_limb_rig_segments_bezier_section_mid'
    md_mains_by_section = getattr(self, 'md_bezierSegMainsBySection', None) or {}
    ml_roll_set = (getattr(self, 'md_roll', None) or {}).get(section_idx) or []
    mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(section_idx))
    _str_midSetup = (
        mBlock.getEnumValueString('segmentMidIKSetup')
        if mBlock.hasAttr('segmentMidIKSetup') else 'none')
    if not mControlMid or _str_midSetup == 'none':
        return
    if section_idx + 1 >= len(ml_handleJoints):
        log.warning('|{0}| >> section {1} | bad handle span'.format(
            _str_func, section_idx))
        return
    mStart = ml_handleJoints[section_idx]
    mEnd = ml_handleJoints[section_idx + 1]
    m_fwd, m_back = _limb_bezier_section_mid_span_drivers(
        mStart, mEnd, ml_mains, md_subs)
    ml_drivers = [m_fwd, m_back]
    log.info(cgmGEN.logString_msg(
        _str_func,
        'section {0} | {1} | drivers {2} -> {3}'.format(
            section_idx, _str_midSetup,
            m_fwd.p_nameShort, m_back.p_nameShort)))

    d_rest = None
    if l_authoredCVs:
        ml_midSubs = list((md_subs or {}).get(_limb_bezier_main_slot_key(mControlMid, ml_mains), []))
        mTop = _limb_bezier_section_mid_top(mControlMid)
        d_rest = {'mControlMid': mControlMid,
                  'ml_midSubs': ml_midSubs,
                  'v_authored': l_authoredCVs[3],
                  'mTop': mTop,
                  'v_pos': mTop.p_position,
                  'v_orient': mTop.p_orient,
                  'l_positions': [mObj.p_position for mObj in [mControlMid] + ml_midSubs]}

    if _str_midSetup == 'prntConstraint':
        mDriver = mControlMid.doCreateAt('joint', setClass='cgmObject')
        mDriver.rename('{0}_mainDriver'.format(mControlMid.p_nameBase))
        mDriver.p_parent = mControlMid.masterGroup
        mControlMid.doStore('mainDriver', mDriver.mNode, 'msg')
        mc.parentConstraint(
            [mObj.mNode for mObj in ml_drivers],
            mControlMid.masterGroup.mNode,
            maintainOffset=True)
        return d_rest

    ml_segHandles = ml_drivers
    if _str_midSetup in ['ribbon', 'ribbonLive']:
        ml_segHandles = _limb_bezier_section_mid_ribbon_joints(ml_drivers)
        log.info(cgmGEN.logString_msg(
            _str_func,
            'section {0} | {1} | ribbon joints {2} -> {3}'.format(
                section_idx, _str_midSetup,
                ml_segHandles[0].p_nameShort, ml_segHandles[-1].p_nameShort)))

    RIGFRAME.limb_segment_mid(
        self, mControlMid, ml_segHandles, section_idx, mRoot,
        ml_trackHandles=ml_drivers)
    if _str_midSetup in ['linearTrack', 'cubicTrack']:
        m_orient_fwd = _limb_bezier_main_forward_driver(
            mStart, ml_mains, md_subs, mRigNull=mRigNull,
            section_idx=section_idx, mBlock=mBlock,
            int_roll_set_len=len(ml_roll_set),
            md_mains_by_section=md_mains_by_section)
        log.info(cgmGEN.logString_msg(
            _str_func,
            'section {0} | mid orient | start {1} | driver {2}'.format(
                section_idx, mStart.p_nameShort, m_orient_fwd.p_nameShort)))
        mc.orientConstraint(
            m_orient_fwd.mNode,
            mControlMid.masterGroup.mNode,
            maintainOffset=True)
    if self.b_squashSetup and _str_midSetup in ['ribbon', 'ribbonLive']:
        mc.scaleConstraint(
            [mObj.mNode for mObj in ml_drivers],
            mControlMid.masterGroup.mNode,
            maintainOffset=True)
    return d_rest


def _limb_rig_segments_bezier_shoulder_stable(
        self, section_idx, mHandle, ml_handleJoints, ml_blendJoints, mRoot,
        mRigNull, mBlock, _jointOrientation):
    """Shoulder (first handleJoint) stable / aim — same contract as ribbon segmentHandles."""
    _str_func = '_limb_rig_segments_bezier_shoulder_stable'
    if not ml_handleJoints or mHandle != ml_handleJoints[0]:
        return
    idx_parent = 0
    mBlendParent = ml_blendJoints[idx_parent]
    _aimForward = ml_handleJoints[idx_parent + 1].p_nameShort

    mStableUp = mBlendParent.doCreateAt()
    mLimbRoot = mRigNull.getMessageAsMeta('limbRoot')
    mStableUp.p_parent = mLimbRoot if mLimbRoot else mRoot
    mStableUp.doStore('cgmName', mHandle)
    mStableUp.doStore('cgmTypeModifier', 'stable')
    mStableUp.doStore('cgmType', 'upObj')
    mStableUp.doName()

    mc.orientConstraint(
        mBlendParent.mNode, mStableUp.mNode,
        maintainOffset=True,
        skip=[_jointOrientation[0], _jointOrientation[1]])

    mAimStable = mHandle.doCreateAt()
    mAimStable.p_parent = mBlendParent
    mAimStable.doStore('cgmName', mHandle)
    mAimStable.doStore('cgmTypeModifier', 'stableStart')
    mAimStable.doStore('cgmType', 'aimer')
    mAimStable.doName()

    if mBlock.getEnumValueString('mainRotAxis') == 'up':
        _defaultStable = 'zxy'
    else:
        _defaultStable = 'xyz'
    mAttr = cgmMeta.cgmAttr(
        mHandle.mNode, 'roStableUp', keyable=True, attrType='enum',
        enum='xyz:yzx:zxy:xzy:yxz:zyx', hidden=False, value=_defaultStable)
    mAttr.doConnectOut('{0}.rotateOrder'.format(mStableUp.mNode))
    ATTR.set_default(mHandle.mNode, 'roStableUp', _defaultStable)

    mAimFollow = mHandle.doCreateAt()
    mAimFollow.p_parent = mBlendParent
    mAimFollow.doStore('cgmName', mHandle)
    mAimFollow.doStore('cgmTypeModifier', 'follow')
    mAimFollow.doStore('cgmType', 'aimer')
    mAimFollow.doName()
    mAimFollow.rotateOrder = self.rotateOrder

    mc.aimConstraint(
        _aimForward, mAimFollow.mNode, maintainOffset=True,
        aimVector=[0, 0, 1], upVector=[0, 1, 0],
        worldUpObject=mBlendParent.mNode, worldUpType='objectrotation',
        worldUpVector=[0, 1, 0])
    mc.aimConstraint(
        _aimForward, mAimStable.mNode, maintainOffset=True,
        aimVector=[0, 0, 1], upVector=[0, 1, 0],
        worldUpObject=mStableUp.mNode, worldUpType='objectrotation',
        worldUpVector=[0, 1, 0])

    const = mc.orientConstraint(
        [mAimStable.mNode, mAimFollow.mNode],
        mHandle.masterGroup.mNode, maintainOffset=False)[0]
    d_blendReturn = NODEFACTORY.createSingleBlendNetwork(
        [mHandle.mNode, 'stable_{0}'.format(section_idx)],
        [mHandle.mNode, 'resRootFollow_{0}'.format(section_idx)],
        [mHandle.mNode, 'resAimFollow_{0}'.format(section_idx)],
        keyable=True)
    targetWeights = mc.orientConstraint(
        const, q=True, weightAliasList=True, maintainOffset=True)
    d_blendReturn['d_result1']['mi_plug'].doConnectOut(
        '%s.%s' % (const, targetWeights[0]))
    d_blendReturn['d_result2']['mi_plug'].doConnectOut(
        '%s.%s' % (const, targetWeights[1]))
    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
    d_blendReturn['d_result2']['mi_plug'].p_hidden = True
    log.debug('|{0}| >> shoulder stable section {1}'.format(_str_func, section_idx))


def _limb_bezier_create_seg_aim_handle(mParent, section_idx, str_end, mRigNull):
    """Ribbon-style segmentHandle DAG parented to main handle (not the artist main orient)."""
    mSegHandle = mParent.doDuplicate(po=True)
    mSegHandle.p_parent = mParent
    mSegHandle.doStore('cgmTypeModifier', 'bezierSegAim_{0}_{1}'.format(section_idx, str_end))
    mSegHandle.doStore('cgmType', 'segHandle')
    mSegHandle.doName()
    ATTR.set_hidden(mSegHandle.mNode, 'radius', True)
    str_attr = 'bezierSegAim_{0}_{1}'.format(section_idx, str_end)
    mRigNull.connectChildNode(mSegHandle.mNode, str_attr, 'rigNull')
    return mSegHandle


def _limb_bezier_seg_handle_reg_curve(
        self, section_idx, mSegHandle, mParent, idx_parent, ml_handleJoints,
        ml_blendJoints, ii_seg, mWorldUpMain=None):
    """
    Reg segmentHandle aim (curveSeg on mParent) — orient drives mSegHandle, not the main.
    Matches ribbon rig_segments Reg handle block.
    """
    mWorldUp = mWorldUpMain or mParent
    mBlendParent = ml_blendJoints[idx_parent]
    mBlendParentsParent = ml_blendJoints[idx_parent - 1]
    _aim_forward = ml_handleJoints[idx_parent + 1].p_nameShort
    _aim_back = ml_handleJoints[idx_parent - 1].p_nameShort

    mAimForward = mSegHandle.doCreateAt()
    mAimForward.p_parent = mSegHandle.p_parent
    mAimForward.doStore('cgmName', mSegHandle)
    mAimForward.doStore('cgmTypeModifier', 'forward')
    mAimForward.doStore('cgmType', 'aimer')
    mAimForward.doName()
    mc.xform(mAimForward.mNode, rotateOrder=self.rotateOrder, p=True)

    mAimBack = mSegHandle.doCreateAt()
    mAimBack.p_parent = mBlendParentsParent
    mc.pointConstraint(mSegHandle.mNode, mAimBack.mNode, maintainOffset=True)
    mAimBack.doStore('cgmName', mSegHandle)
    mAimBack.doStore('cgmTypeModifier', 'back')
    mAimBack.doStore('cgmType', 'aimer')
    mAimBack.doName()
    mc.xform(mAimBack.mNode, rotateOrder=self.rotateOrder, p=True)

    _d_aim = {
        'worldUpType': 'objectrotation',
        'upVector': self.v_twistUp,
        'worldUpObject': mWorldUp.mNode,
        'worldUpVector': self.v_twistUp}
    mc.aimConstraint(
        _aim_forward, mAimForward.mNode, maintainOffset=False,
        aimVector=[0, 0, 1], **_d_aim)
    mc.aimConstraint(
        _aim_back, mAimBack.mNode, maintainOffset=False,
        aimVector=[0, 0, -1], **_d_aim)

    if ii_seg == 0:
        const = mc.orientConstraint(
            [mAimBack.mNode, mAimForward.mNode], mSegHandle.mNode,
            maintainOffset=False)[0]
    else:
        const = mc.orientConstraint(
            [mAimForward.mNode, mAimBack.mNode], mSegHandle.mNode,
            maintainOffset=False)[0]
    ATTR.set(const, 'interpType', 2)

    str_curve = 'curveSeg_{0}'.format(section_idx)
    if not mc.attributeQuery(str_curve, node=mParent.mNode, exists=True):
        d_blendReturn = NODEFACTORY.createSingleBlendNetwork(
            [mParent.mNode, str_curve],
            [mParent.mNode, 'resRootFollow_{0}'.format(section_idx)],
            [mParent.mNode, 'resAimFollow_{0}'.format(section_idx)],
            keyable=True)
        targetWeights = mc.orientConstraint(
            const, q=True, weightAliasList=True, maintainOffset=True)
        d_blendReturn['d_result1']['mi_plug'].doConnectOut(
            '%s.%s' % (const, targetWeights[0]))
        d_blendReturn['d_result2']['mi_plug'].doConnectOut(
            '%s.%s' % (const, targetWeights[1]))
        d_blendReturn['d_result1']['mi_plug'].p_hidden = True
        d_blendReturn['d_result2']['mi_plug'].p_hidden = True
        ATTR.set_default(mParent.mNode, str_curve, 0.0)

    if not mParent.masterGroup.getConstraintsTo(typeFilter='orient'):
        mc.orientConstraint(
            [mBlendParentsParent.mNode, mBlendParent.mNode],
            mParent.masterGroup.mNode, maintainOffset=False)
    return mSegHandle


def _limb_bezier_drive_subs_from_seg_handle(ml_subs, mSegHandle):
    """Sub Bezier CV controls follow seg aim DAG (position + orient)."""
    for mSub in ml_subs or []:
        if not mSub:
            continue
        mc.parentConstraint(
            mSegHandle.mNode, mSub.masterGroup.mNode, maintainOffset=True)


def _limb_rig_segments_bezier_section_seg_aims(
        self, section_idx, mRigNull, ml_handleJoints, ml_blendJoints, ml_mains,
        md_subs, mAuthoredCurve=None, ml_subs_per_main=None):
    """
    Per-section segment aim drivers at interior mains (elbow): curveSeg_{section}
    on the main handle, orient on segHandle DAG, subs parented to segHandle.

    mAuthoredCurve: the setup turns the main to half its bend, which swings the subs under it. With an
    authored curve the subs are put back on their CVs before their constraints record an offset.
    """
    _str_func = '_limb_rig_segments_bezier_section_seg_aims'
    if not ml_mains or len(ml_handleJoints) < 3:
        return

    mStart = ml_mains[0]
    mEnd = ml_mains[-1]
    l_toDrive = []#...(subs, seg handle), authored curve only

    def _is_interior(m_main):
        return m_main not in (ml_handleJoints[0], ml_handleJoints[-1])

    # Section end main (e.g. elbow on shoulder–elbow span): back subs + ii=1
    if _is_interior(mEnd):
        idx_parent = ml_handleJoints.index(mEnd)
        mSeg = _limb_bezier_create_seg_aim_handle(
            mEnd, section_idx, 'end', mRigNull)
        _limb_bezier_seg_handle_reg_curve(
            self, section_idx, mSeg, mEnd, idx_parent, ml_handleJoints,
            ml_blendJoints, ii_seg=1, mWorldUpMain=mStart)
        str_slot = _limb_bezier_main_slot_key(mEnd, ml_mains)
        ml_back, _ml_fwd = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
            (md_subs or {}).get(str_slot, []))
        if mAuthoredCurve:
            l_toDrive.append((ml_back, mSeg))
        else:
            _limb_bezier_drive_subs_from_seg_handle(ml_back, mSeg)
        log.debug('|{0}| >> section {1} end | {2} | back subs {3}'.format(
            _str_func, section_idx, mEnd.p_nameShort, len(ml_back)))

    # Section start main (e.g. elbow on elbow–wrist span): forward subs + ii=0
    if section_idx > 0 and _is_interior(mStart):
        idx_parent = ml_handleJoints.index(mStart)
        mSeg = _limb_bezier_create_seg_aim_handle(
            mStart, section_idx, 'start', mRigNull)
        _limb_bezier_seg_handle_reg_curve(
            self, section_idx, mSeg, mStart, idx_parent, ml_handleJoints,
            ml_blendJoints, ii_seg=0, mWorldUpMain=mStart)
        str_slot = _limb_bezier_main_slot_key(mStart, ml_mains)
        _ml_back, ml_fwd = BEZIERIKBLOCK.bezier_ik_subs_split_by_modifier(
            (md_subs or {}).get(str_slot, []))
        if mAuthoredCurve:
            l_toDrive.append((ml_fwd, mSeg))
        else:
            _limb_bezier_drive_subs_from_seg_handle(ml_fwd, mSeg)
        log.debug('|{0}| >> section {1} start | {2} | forward subs {3}'.format(
            _str_func, section_idx, mStart.p_nameShort, len(ml_fwd)))

    if l_toDrive:
        RIGBEZIER.bezier_handles_snap_to_curve(mAuthoredCurve, ml_mains, ml_subs_per_main)
        for ml_subs, mSeg in l_toDrive:
            _limb_bezier_drive_subs_from_seg_handle(ml_subs, mSeg)


def _limb_bezier_connect_section_twist(
        mDriverCurve, mIKHandle, mBlock, ml_mains, d_orientation, str_mainRotAxis=None):
    """Per roll section: driver twist + spline IK Object Rotation Up (Start/End)."""
    if not mDriverCurve or not ml_mains:
        return
    BEZIERIKBLOCK.bezier_ik_connect_spline_advanced_twist(
        mDriverCurve,
        mIKHandle,
        mBlock,
        d_orientation,
        mWorldUpStart=ml_mains[0],
        mWorldUpEnd=ml_mains[-1],
        str_mainRotAxis=str_mainRotAxis,
        wire_driver_twist_from_mains=True)


def _limb_bezier_block_squash_mode(mBlock):
    if not mBlock.hasAttr('squash') or not mBlock.squash:
        return 'none'
    return mBlock.getEnumValueString('squash')


def _limb_bezier_volume_squash_active(mBlock):
    return _limb_bezier_block_squash_mode(mBlock) in ['simple', 'both']


def _limb_bezier_should_run_spline_stretch(self, mBlock):
    """
    IK.bezier_spline_stretch on roll seg chains when scaleSetup is on.
    squash:none → stretch + settings.stretch only (squash attr pinned 0).
    """
    if not getattr(self, 'b_scaleSetup', False):
        return False
    _mode = _limb_bezier_block_squash_mode(mBlock)
    if _mode in ['simple', 'both', 'none']:
        return True
    return False


def _limb_bezier_inflate_slide_global_spec(mRigNull, l_rollKeys):
    """
    Span count across roll sections for squashInflate slide (one slot per stretch span).
    Limb-end wrist tip inflate is skipped on the last roll section (see skipTipInflate).
    Returns (total_span_slots, {section_idx: start_index}).
    """
    md_start = {}
    int_run = 0
    for section_idx in l_rollKeys:
        ml_seg = mRigNull.msgList_get('segJoints_{0}'.format(section_idx)) or []
        int_n = max(0, len(ml_seg) - 1) if len(ml_seg) >= 2 else 0
        md_start[section_idx] = int_run
        int_run += int_n
    return int_run, md_start


def _limb_bezier_section_squash_factor_mode(section_idx, l_rollKeys):
    if section_idx == l_rollKeys[0]:
        return 'midPeak'
    if section_idx == l_rollKeys[-1]:
        return 'blendDown'
    return 'max'


def _limb_rig_segments_bezier_squash_stretch(
        self, section_idx, mRigNull, mBlock, ml_ikUse, mDriverCurve,
        mPlug_masterScale, l_rollKeys, str_base, d_squash_share):
    """Settings stretch (+ optional volume squash) on seg IK chain."""
    _str_func = '_limb_rig_segments_bezier_squash_stretch'
    if not _limb_bezier_should_run_spline_stretch(self, mBlock):
        log.debug('|{0}| >> section {1} | stretch skipped (scaleSetup/squash mode)'.format(
            _str_func, section_idx))
        return

    _b_volume_squash = _limb_bezier_volume_squash_active(mBlock)
    _str_aim = BEZIERIKBLOCK.bezier_ik_stretch_aim_axis(self)
    _squash_factor_mode = _limb_bezier_section_squash_factor_mode(
        section_idx, l_rollKeys)
    _squash_main = (
        (d_squash_share or {}).get('squashStretchMain')
        or (getattr(self, 'd_squashStretch', None) or {}).get('squashStretchMain')
        or 'arcLength')
    if mBlock.squashMeasure:
        _squash_main = mBlock.getEnumValueString('squashMeasure') or _squash_main

    b_scale_stretch = self.str_segmentStretchBy == 'scale'
    for mJnt in ml_ikUse:
        mJnt.segmentScaleCompensate = b_scale_stretch

    mSettings = mRigNull.getMessageAsMeta('settings')
    log.info(cgmGEN.logString_msg(
        _str_func,
        'section {0} | aim:{1} stretchBy:{2} measure:{3} volumeSquash:{4}'.format(
            section_idx, _str_aim, self.str_segmentStretchBy,
            _squash_main, _b_volume_squash)))

    _inflate_global_count = None
    _inflate_global_start = None
    _extra_inflate_control = BEZIERIKBLOCK.block_squash_inflate_control(mBlock)
    if _extra_inflate_control and _b_volume_squash:
        _int_total = getattr(self, '_limbBezierInflateSlideGlobalCount', 0)
        if _int_total > 1:
            _inflate_global_count = _int_total
            _md_starts = getattr(self, '_limbBezierInflateSlideGlobalStarts', None) or {}
            _inflate_global_start = _md_starts.get(section_idx, 0)

    _d_ss = getattr(self, 'd_squashStretch', None) or {}
    _str_inflate_mode = _d_ss.get('squashInflateFactorMode')
    if not _str_inflate_mode:
        _str_inflate_mode = BEZIERIKBLOCK.block_squash_inflate_factor_mode(
            mBlock, _squash_factor_mode)
    _f_inflate_min, _f_inflate_max = BEZIERIKBLOCK.block_squash_inflate_factor_min_max(
        mBlock, _d_ss)
    log.info(cgmGEN.logString_msg(
        _str_func,
        'section {0} | squashInflateFactorMode:{1} | inflateMin:{2} inflateMax:{3} | squashFactorMode:{4}'.format(
            section_idx, _str_inflate_mode, _f_inflate_min, _f_inflate_max,
            _squash_factor_mode)))

    _b_inflate_direct_parents = bool(_extra_inflate_control)
    d_stretch = IK.bezier_spline_stretch(
        jointList=[mObj.mNode for mObj in ml_ikUse],
        mDriverCurve=mDriverCurve,
        mSettings=mSettings,
        aimAxis=_str_aim,
        stretchBy=self.str_segmentStretchBy,
        globalScalePlug=mPlug_masterScale.p_combinedShortName if mPlug_masterScale else None,
        baseName=str_base,
        squashStretchMain=_squash_main,
        extraSquashControl=mBlock.squashExtraControl if _b_volume_squash else False,
        extraInflateControl=bool(_extra_inflate_control),
        squashFactorMin=mBlock.squashFactorMin,
        squashFactorMax=mBlock.squashFactorMax,
        squashFactorMode=_squash_factor_mode,
        inflateSlideGlobalCount=_inflate_global_count,
        inflateSlideGlobalStart=_inflate_global_start,
        inflateFactorMin=_f_inflate_min,
        inflateFactorMax=_f_inflate_max,
        inflateFactorMode=_str_inflate_mode,
        inflateFactorBaseName='{0}_inflate'.format(self.d_module['partName']),
        parentGutsTo=mRigNull,
        inflateDriveDirectParents=_b_inflate_direct_parents,
        skipTipInflate=(section_idx == l_rollKeys[-1]),
        useUndoChunk=False)

    if d_stretch:
        if getattr(self, 'd_limbBezierStretchBySection', None) is None:
            self.d_limbBezierStretchBySection = {}
        self.d_limbBezierStretchBySection[section_idx] = d_stretch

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


def _limb_bezier_inflate_parent_direct_controls(
        self, mRigNull, ml_blendJoints, l_rollKeys):
    """Bezier roll sections: inflateScale inserted above rig direct masterGroup (DAG parent preserved)."""
    _str_func = '_limb_bezier_inflate_parent_direct_controls'
    d_stretchBySection = getattr(self, 'd_limbBezierStretchBySection', None) or {}
    if not d_stretchBySection:
        return []

    _str_aim = BEZIERIKBLOCK.bezier_ik_stretch_aim_axis(self)
    ml_inflate_nodes = []
    for section_idx in l_rollKeys:
        d_stretch = d_stretchBySection.get(section_idx)
        if not d_stretch or not d_stretch.get('inflateDriveDirectParents'):
            continue
        l_plugs = d_stretch.get('l_inflateDirectPlugs') or []
        if not l_plugs:
            continue

        ml_segJoints = mRigNull.msgList_get(
            'segJoints_{0}'.format(section_idx)) or []
        if not ml_segJoints:
            continue

        l_entries = []
        for d_plug in l_plugs:
            int_i = d_plug.get('i', 0)
            str_scale_plug = d_plug.get('str_plug')
            if int_i < 0 or int_i >= len(ml_segJoints) or not str_scale_plug:
                continue
            m_seg = ml_segJoints[int_i]
            m_rig = m_seg.getMessageAsMeta('drivenJoint')
            if not m_rig:
                ml_roll = (getattr(self, 'md_roll', None) or {}).get(
                    section_idx) or []
                if int_i < len(ml_roll):
                    m_rig = ml_roll[int_i].getMessageAsMeta('rigJoint')
            if not m_rig:
                log.warning(cgmGEN.logString_msg(
                    _str_func,
                    'skip plug | section:{0} idx:{1} | no rigJoint'.format(
                        section_idx, int_i)))
                continue
            log.info(cgmGEN.logString_msg(
                _str_func,
                'wire | section:{0} segIdx:{1} | seg:{2} | rig:{3}'.format(
                    section_idx, int_i, m_seg.p_nameShort, m_rig.p_nameShort)))
            l_entries.append({
                'm_rig': m_rig,
                'str_plug': str_scale_plug,
            })

        ml_inflate_nodes.extend(
            BEZIERIKBLOCK.bezier_inflate_parent_direct_controls(
                d_stretch, _str_aim, l_entries))

    log.info(cgmGEN.logString_msg(
        _str_func, 'wired | count:{0}'.format(len(ml_inflate_nodes))))
    return ml_inflate_nodes


def _limb_bezier_rigjoint_scale_from_seg_drivers(self, ml_rigJoints):
    """Ribbon final squash pass — seg drivers scale rig joints (not handle locks)."""
    if not getattr(self, 'b_squashSetup', False):
        return
    if self.str_segmentStretchBy == 'scale':
        return
    for mJnt in ml_rigJoints[:self.int_handleEndIdx]:
        ml_drivers = mJnt.msgList_get('driverJoints')
        if not ml_drivers:
            continue
        if mJnt.masterGroup.getConstraintsTo(typeFilter='scale'):
            continue
        mc.scaleConstraint(
            [mObj.mNode for mObj in ml_drivers],
            mJnt.masterGroup.mNode,
            maintainOffset=True)


def _limb_rig_segments_bezier_handle_aims(
        self, mRigNull, mRoot, mBlock, ml_handleJoints, ml_blendJoints,
        l_rollKeys, _jointOrientation):
    """Shoulder stable on first main (ribbon first-handle on artist control)."""
    if not ml_handleJoints or not l_rollKeys:
        return
    sec_first = l_rollKeys[0]
    mShoulder = ml_handleJoints[0]
    if mShoulder:
        _limb_rig_segments_bezier_shoulder_stable(
            self, sec_first, mShoulder, ml_handleJoints, ml_blendJoints,
            mRoot, mRigNull, mBlock, _jointOrientation)


def _limb_bezier_section_authored_finish(
        section_idx, ml_handleJoints, ml_mains, ml_subs_per_main, l_authoredCVs,
        l_restPositions, mDriverCurve, d_midRest=None):
    """
    Last step for a section with a prerig-authored curve: settle the limb end tangent and the mid, then log the
    proof lines.

    l_restPositions: segment joint positions before spline IK moved them. Off the curve here means the
    skeleton was built before the prerig curve was last edited.
    """
    _str_func = '_limb_rig_segments_bezier_section'#...reports for that step
    l_targets = _limb_bezier_authored_sub_targets(ml_mains, ml_subs_per_main, l_authoredCVs)

    # followRoot can roll the limb end main (wrist / ankle), swinging the sub under it. Nothing constrains that sub.
    for mMain, mSub, v_cv in l_targets:
        if mMain.mNode == ml_handleJoints[-1].mNode:
            (mSub.getMessageAsMeta('masterGroup') or mSub).p_position = v_cv

    # Held again because the mid follows the end sub, which followRoot can turn.
    if d_midRest:
        _limb_bezier_section_mid_hold(section_idx, d_midRest)
        log.info(cgmGEN.logString_msg(
            '_limb_rig_segments_bezier_section_mid', 'section {0} | mid to CV: {1:.4f}'.format(
                section_idx, DIST.get_distance_between_points(
                    d_midRest['v_authored'], d_midRest['mControlMid'].p_position))))

    log.info(cgmGEN.logString_msg(
        _str_func, 'section {0} | prerig curve | max joint to curve: {1:.4f}'.format(
            section_idx,
            max([DIST.get_closest_point(v_pos, mDriverCurve.mNode)[1] for v_pos in l_restPositions]))))

    l_interior = [mObj.mNode for mObj in ml_handleJoints[1:-1]]
    l_elbow = [DIST.get_distance_between_points(mSub.p_position, v_cv)
               for mMain, mSub, v_cv in l_targets
               if mMain.mNode in l_interior]
    if l_elbow:
        log.info(cgmGEN.logString_msg(
            _str_func, 'section {0} | elbow sub to CV: {1:.4f}'.format(section_idx, max(l_elbow))))


def _limb_rig_segments_bezier_section(
        self, section_idx, mRigNull, mBlock, mModule, ml_blendJoints,
        l_rollKeys, _d_ribbonShare):
    """Bezier IK spline + CV wire for one limb roll section (segmentType bezier)."""
    _str_func = '_limb_rig_segments_bezier_section'
    ml_segJoints = mRigNull.msgList_get('segJoints_{0}'.format(section_idx)) or []
    if len(ml_segJoints) < 2:
        log.warning('|{0}| >> section {1} | need 2+ seg joints, got {2}'.format(
            _str_func, section_idx, len(ml_segJoints)))
        return

    _limb_bezier_reinit_session_meta(self)
    md_mains = getattr(self, 'md_bezierSegMainsBySection', None) or {}
    ml_mains = md_mains.get(section_idx)
    if not ml_mains:
        ml_set = (self.md_roll or {}).get(section_idx) or []
        ml_mains = _limb_bezier_section_mains(
            mRigNull, mBlock, section_idx, len(ml_set))
    if len(ml_mains) < 2:
        log.warning('|{0}| >> section {1} | need 2+ bezier mains'.format(
            _str_func, section_idx))
        return

    md_subs = (getattr(self, 'md_bezierIKSubsBySection', None) or {}).get(section_idx)
    if not md_subs:
        md_subs = {}
        for mMain in ml_mains:
            str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
            ml_slot = mRigNull.msgList_get(
                _limb_bezier_ik_slot_msglist_attr(str_slot, section_idx))
            if ml_slot:
                md_subs[str_slot] = ml_slot

    ml_bezierSubsPerMain = []
    for mMain in ml_mains:
        str_slot = _limb_bezier_main_slot_key(mMain, ml_mains)
        ml_bezierSubsPerMain.append(list((md_subs or {}).get(str_slot, [])))

    ml_handleJoints = mRigNull.msgList_get('handleJoints') or []
    mRoot = mRigNull.rigRoot
    _jointOrientation = self.d_orientation['str']
    str_base = '{0}_seg_{1}_bezier'.format(self.d_module['partName'], section_idx)

    # ikSplineBezierMode=prerig: controls go to the authored CVs before anything constrains them.
    d_authored = _limb_prerig_bezier_section_get(mBlock, section_idx)
    mAuthoredCurve = None
    l_authoredCVs = None
    if d_authored:
        mAuthoredCurve = BEZIERIKBLOCK.bezier_prerig_curve_copy_for_rig(
            mBlock, str_base, len(ml_mains), section=d_authored['prerigIdx'])
        _mCurve, str_shape = RIGBEZIER.bezier_curve_resolve(mAuthoredCurve)
        # Recorded now: once wired, the CVs follow the controls and can't show that a control moved.
        l_authoredCVs = [mc.pointPosition(str_cv, world=True)
                         for str_cv in mc.ls('{0}.cv[*]'.format(str_shape), flatten=True)]
        l_restPositions = [mJnt.p_position for mJnt in ml_segJoints]
        RIGBEZIER.bezier_handles_snap_to_curve(mAuthoredCurve, ml_mains, ml_bezierSubsPerMain)

    _limb_rig_segments_bezier_section_seg_aims(
        self, section_idx, mRigNull, ml_handleJoints, ml_blendJoints,
        ml_mains, md_subs, mAuthoredCurve=mAuthoredCurve, ml_subs_per_main=ml_bezierSubsPerMain)

    for mJnt in ml_segJoints:
        mJnt.drawStyle = 2
        ATTR.set(mJnt.mNode, 'radius', 0)
        mJnt.segmentScaleCompensate = False

    ml_segJoints[0].parent = ml_blendJoints[section_idx]

    res_segScale = self.UTILS.get_blockScale(
        self, 'segMeasure_{0}'.format(section_idx), ml_segJoints)
    mPlug_masterScale = res_segScale[0]
    mMasterCurve = res_segScale[1]
    self.fnc_connect_toRigGutsVis(mMasterCurve)
    mMasterCurve.p_parent = (
        ml_blendJoints[section_idx].getMessageAsMeta('scaleJoint')
        or ml_blendJoints[section_idx])

    ml_ikUse = copy.copy(ml_segJoints)
    mIKSplineEnd = ml_segJoints[-1].doDuplicate()
    mIKSplineEnd.rename('{0}_splineEnd'.format(ml_segJoints[-1].p_nameBase))
    ml_ikUse[-1] = mIKSplineEnd
    mIKSplineEnd.p_parent = ml_segJoints[-1].p_parent

    int_bezier_sections = max(1, len(ml_mains) - 1)

    log.info(cgmGEN.logString_msg(
        _str_func,
        'section {0} | mains={1} subs={2} joints={3} sections={4}'.format(
            section_idx,
            len(ml_mains),
            sum(len(ml) for ml in ml_bezierSubsPerMain),
            len(ml_ikUse),
            int_bezier_sections)))

    _str_bezier_mode = BEZIERIKBLOCK.block_bezier_anchor_mode(mBlock)
    res_bezier = IK.bezier_spline(
        jointList=[mObj.mNode for mObj in ml_ikUse],
        baseName=str_base,
        bezierSections=int_bezier_sections,
        useBezierCurve=mAuthoredCurve.mNode if mAuthoredCurve else None,
        driverMatchBezier=bool(mAuthoredCurve),
        bezierAnchorMode=_str_bezier_mode,
        advancedTwistSetup=True,
        moduleInstance=mModule,
        useUndoChunk=False)

    mBezierCurve = res_bezier['mBezierCurve']
    mDriverCurve = res_bezier['mDriverCurve']
    mIKHandle = res_bezier['mIKHandle']

    str_suffix = '_{0}'.format(section_idx)
    mRigNull.connectChildNode(
        mBezierCurve.mNode, 'bezierIKCurve{0}'.format(str_suffix), 'rigNull')
    mRigNull.connectChildNode(
        mDriverCurve.mNode, 'bezierIKDriverCurve{0}'.format(str_suffix), 'rigNull')
    mRigNull.connectChildNode(
        mIKHandle.mNode, 'ikSplineHandle{0}'.format(str_suffix), 'rigNull')

    res_wire = RIGBEZIER.bezier_controls_wire_from_handles(
        mBezierCurve,
        ml_anchorControls=ml_mains,
        ml_subs_per_main=ml_bezierSubsPerMain,
        baseName=str_base,
        templateCurve=True,
        snapHandles=not mAuthoredCurve)#...authored: already on the CVs, and the elbow subs are constrained by now
    mRigNull.connectChildNode(
        res_wire['mControlsGroup'].mNode,
        'bezierIKControlsGrp{0}'.format(str_suffix),
        'rigNull')

    d_midRest = _limb_rig_segments_bezier_section_mid(
        self, section_idx, mRigNull, mBlock, ml_handleJoints, mRoot,
        ml_mains, md_subs, l_authoredCVs=l_authoredCVs)
    if d_midRest:
        # Before stretch: it records the rest length from the live curve, which the mid drives.
        _limb_bezier_section_mid_hold(section_idx, d_midRest)

    if mPlug_masterScale and mDriverCurve.hasAttr('masterScale'):
        mDriverCurve.doConnectIn('masterScale', mPlug_masterScale.p_combinedShortName)

    _limb_bezier_connect_section_twist(
        mDriverCurve, mIKHandle, mBlock, ml_mains, self.d_orientation,
        str_mainRotAxis=getattr(self, 'str_mainRotAxis', None))

    mc.pointConstraint(
        [mIKSplineEnd.mNode], ml_segJoints[-1].mNode, maintainOffset=True)

    _limb_rig_segments_bezier_squash_stretch(
        self, section_idx, mRigNull, mBlock, ml_ikUse, mDriverCurve,
        mPlug_masterScale, l_rollKeys, str_base, _d_ribbonShare)

    int_rig_handle_end = len(ml_handleJoints) - 1
    # Culled rig end main (ankle before ball/toe): ball/leverEnd profiles.
    if (mBlock.addBall or mBlock.addLeverEnd) and section_idx + 1 == int_rig_handle_end:
        _limb_rig_segments_bezier_end_main_follow_root(
            self, section_idx, ml_handleJoints[int_rig_handle_end],
            ml_handleJoints, ml_blendJoints, mBlock, _jointOrientation)
    elif section_idx == l_rollKeys[-1]:
        _limb_rig_segments_bezier_end_main_follow_root(
            self, section_idx, ml_mains[-1],
            ml_handleJoints, ml_blendJoints, mBlock, _jointOrientation)

    if mAuthoredCurve:
        _limb_bezier_section_authored_finish(
            section_idx, ml_handleJoints, ml_mains, ml_bezierSubsPerMain, l_authoredCVs,
            l_restPositions, mDriverCurve, d_midRest=d_midRest)

    log.debug(cgmGEN._str_subLine)
    return []


#Rig build stuff goes through the rig build factory ------------------------------------------------------
def rig_prechecks(self):
    try:
        _str_func = 'rig_prechecks'
        log.debug(cgmGEN.logString_start(_str_func))
        
        mBlock = self.mBlock
        
        #if not mBlock.ikSetup:
        #    self.l_precheckErrors.append('Must have ikSetup currently')
            
        if mBlock.addLeverEnd and mBlock.numControls < 3:
            self.l_precheckErrors.append('Quad Setup needs at least 3 controls')
            
            
        #if mBlock.root_dynParentScaleMode:
        #    if mBlock.rigSetup:
        #        self.l_precheckErrors.append('rigSetup should be default when dynParentScaleMode is on')
            
        str_ikSetup = mBlock.getEnumValueString('ikSetup')
        if str_ikSetup in ['ribbonLive','ribbon']:
            self.l_precheckErrors.append("{0} not supported yet".format(str_ikSetup))
        
        str_ikEnd = mBlock.getEnumValueString('ikEnd')
        if str_ikEnd in ['tipCombo']:
            self.l_precheckErrors.append("{0} no longer supported".format(str_ikEnd))
            
        str_squash = mBlock.getEnumValueString('squash')
        #if str_squash in ['simple']:
        #    self.l_precheckErrors.append("'{0}' squash mode not ready. Pick another for now.".format(str_squash))
            
        if mBlock.numControls < 3 and str_ikEnd != 'default':
            self.l_precheckWarnings.append('With less than 3 controls, using ikEnd of default')
            mBlock.ikEnd = 'default'
        elif str_ikEnd == 'default':
            if mBlock.addBall:
                self.l_precheckErrors.append("default ikEnd and hasBallJoint on. | Fix this setting. If you have a ball, you should probably be a pad or foot")
            
            
        for mObj in mBlock.moduleTarget.rigNull.msgList_get('moduleJoints'):
            if not mObj.p_parent:
                self.l_precheckErrors.append("Joint not parented: {0} | Reskeletonize.".format(mObj.mNode))
        
        _rollCount = mBlock.datList_get('rollCount')
        str_segmentType = mBlock.getEnumValueString('segmentType')
        str_squashMeasure= mBlock.getEnumValueString('squashMeasure')
        
        if str_segmentType in ['curve','linear'] and str_squashMeasure == 'pointDist':
            self.l_precheckErrors.append("segmentType {} and pointDist on | Not implemented | Use ribbon or ribbonLive".format(str_segmentType))
            
        if not sum(_rollCount) and str_segmentType == 'ribbon':
            self.l_precheckErrors.append("No roll and segmentType ribbon. | you're going to want curve segmentType or add some roll. ")
            
        if sum(_rollCount) and str_segmentType == 'parent':
            self.l_precheckErrors.append("Roll and segmentType parent. | parent segmentType is for when you don't have roll joints ")

        if str_segmentType == 'bezier':
            if not sum(_rollCount):
                self.l_precheckErrors.append(
                    'segmentType bezier requires roll sections (rollCount)')
            if str_squashMeasure == 'pointDist':
                self.l_precheckWarnings.append(
                    'squashMeasure pointDist is experimental — prefer arcLength for production rigs.')
            self.l_precheckErrors.extend(_limb_prerig_bezier_precheck_errors(mBlock))
            
        #str_ikEnd = mBlock.getEnumValueString('ikEnd')
        #ml_formHandles = mBlock.msgList_get('formHandles')
        #if not mBlock.ikEnd and ml_formHandles[-1].getMessage('pivotHelper')
            
        
        #if mBlock.getEnumValueString('squashMeasure') == 'pointDist':
        #    self.l_precheckErrors.append('pointDist squashMeasure mode not recommended')
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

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
        self.ml_formHandles=ml_formHandles
        ml_prerigHandles = mBlock.msgList_get('prerigHandles')
        self.mHandleFactory = mBlock.asHandleFactory()
        self.ml_prerigHandles = ml_prerigHandles
        ml_handleJoints = mPrerigNull.msgList_get('handleJoints')
        mMasterNull = self.d_module['mMasterNull']
        
        self.mRootFormHandle = ml_formHandles[0]
        self.b_ikNeedEnd = False
        self.b_pivotSetup = False
        self.mPivotHelper = False
        self.b_leverEnd = mBlock.addLeverEnd
        log.debug("|{0}| >> Quad | self.b_leverEnd: {1} ".format(_str_func,self.b_leverEnd))
        
        self.ml_shapers = mBlock.UTILS.shapers_get(mBlock)
        
        #Vector ====================================================================================
        self.mVec_up = mBlock.atUtils('prerig_get_upVector')
        log.debug("|{0}| >> self.mVec_up: {1} ".format(_str_func,self.mVec_up))

        
        #Initial option checks ============================================================================    
        #if mBlock.scaleSetup:
        #    raise NotImplementedError,"Haven't setup scale yet."
        #if mBlock.ikSetup >=1:
            #raise NotImplementedError,"Haven't setup ik mode: {0}".format(ATTR.get_enumValueString(mBlock.mNode,'ikSetup'))
            
        
        for k in ['rigSetup','ikRollSetup','ikExtendSetup','addBall','ikOrientEndTo','addLeverBase','addLeverEnd','addToe','segmentType','buildEnd','ikLeverEndLock',
                  'root_dynParentMode','root_dynParentScaleMode','segmentStretchBy','ikDynParentMode','fkDynParentMode']:
            self.__dict__['str_{0}'.format(k)] = ATTR.get_enumValueString(mBlock.mNode,k)

        self.md_bezierIKSubsBySection = {}
        self.md_bezierIKTrackCurvesBySection = {}
        self.md_bezierIKSubControlsBySection = {}
        self.md_bezierSegMainsBySection = {}
            
        #self.str_rigSetup = ATTR.get_enumValueString(mBlock.mNode,'rigSetup')
        #self.str_ikRollSetup = ATTR.get_enumValueString(mBlock.mNode,'ikRollSetup')
        #self.str_ikExtendSetup = ATTR.get_enumValueString(mBlock.mNode,'ikExtendSetup')
        
        
        self.b_legMode = False
        
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
        
        if 'leg' in mBlock.blockProfile or str_ikEnd in ['pad','foot']:
            log.debug("|{0}| >> 'leg' setup...".format(_str_func))
            self.b_legMode = True
        
        #Single chain ============================================================================
        self.b_singleChain = False
        ml_joints = self.d_joints['ml_skinJoints']
        len_joints = len(ml_joints)
        len_prerigHandles = len(ml_prerigHandles)
        
        if len_prerigHandles > len_joints and len_joints<3:
            self.b_ikNeedEnd = True
            
        if mBlock.numControls <= 2 and len_joints <=2:
            self.b_singleChain = True
            if len_joints ==1:
                self.b_ikNeedEnd = True
    
            
        log.debug("|{0}| >> Single chain | self.b_singleChain: {1} ".format(_str_func,self.b_singleChain))
        log.debug("|{0}| >> IK Need End | self.b_ikNeedEnd: {1} ".format(_str_func,self.b_ikNeedEnd))
        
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
        
        #Lever ============================================================================    
        _b_lever = False
        self.b_leverJoint = False
        ml_formHandlesUse = copy.copy(ml_formHandles)
        ml_fkShapeHandles = copy.copy(ml_prerigHandles)
        _buildLeverBase = mBlock.addLeverBase
        self.b_needLever = False
        if _buildLeverBase:
            _b_lever = True        
            if _buildLeverBase == 2:
                self.b_leverJoint = True
            else:
                self.b_needLever = True
                log.debug("|{0}| >> Need leverJoint | self.b_leverJoint ".format(_str_func))
            self.mRootFormHandle = ml_formHandles[1]
            ml_formHandlesUse = ml_formHandlesUse[1:]
            
            ml_fkShapeHandles = ml_fkShapeHandles[1:]
        self.b_lever = _b_lever
            
        self.ml_fkShapeTargets = ml_fkShapeHandles
        self.ml_formHandlesUse = ml_formHandlesUse

        if not self.b_singleChain:
            self.int_formHandleMidIdx = MATH.get_midIndex(len(ml_formHandlesUse))
            self.mMidFormHandle = ml_formHandles[self.int_formHandleMidIdx]
                
            log.debug("|{0}| >> Lever: {1}".format(_str_func,self.b_lever))    
            log.debug("|{0}| >> self.mRootFormHandle : {1}".format(_str_func,self.mRootFormHandle))
            log.debug("|{0}| >> self.mMidFormHandle : {1}".format(_str_func,self.mMidFormHandle))    
            log.debug("|{0}| >> Mid self.int_formHandleMidIdx idx: {1}".format(_str_func,self.int_formHandleMidIdx))
        
        
            #Pivot checks ============================================================================
            mPivotHolderHandle = ml_formHandles[-1]
            self.b_pivotSetup = False
            self.mPivotHelper = False
            if mPivotHolderHandle.getMessage('pivotHelper'):
                log.debug("|{0}| >> Pivot setup needed".format(_str_func))
                self.b_pivotSetup = True
                self.mPivotHelper = mPivotHolderHandle.getMessageAsMeta('pivotHelper')
                log.debug(cgmGEN._str_subLine)
            
        
        #Frame Handles =============================================================================
        _ml_handleTargetsRaw = mPrerigNull.msgList_get('handleJoints')
        self.ml_handleTargets = copy.copy(_ml_handleTargetsRaw)
        if self.b_leverJoint:
            log.debug("|{0}| >> handleJoint lever cull...".format(_str_func))        
            self.ml_handleTargets = self.ml_handleTargets[1:]
            ml_handleJoints = ml_handleJoints[1:]
            
        self.mToe = False
        self.mBall = False
        self.int_handleEndIdx = -1
        self.int_handleEndBaseIdx = -1
        
        self.b_cullFKEnd = False
        self.b_ikNeedFullChain = False
        l= []
        
        _buildBall = mBlock.addBall
        _buildToe = mBlock.addToe
        
        #New extra handle check to know some settings at segment build -----------------------------------------------
        self.b_extraHandles = bool(_buildBall or _buildToe or mBlock.getBlockChildren())
        if self.str_buildEnd == 'dag' and self.b_extraHandles != True:
            self.b_extraHandles = False
        #....----------------------------------------------------------------------------------------------
        
        
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')
        log.debug("|{0}| >> IK End: {1}".format(_str_func,format(str_ikEnd)))
        
        if _buildToe == 2:
            self.mToe = self.ml_handleTargets.pop(-1)
            log.debug("|{0}| >> mToe: {1}".format(_str_func,self.mToe))              
            self.int_handleEndIdx -=1
            self.int_handleEndBaseIdx -=1
            
        if _buildBall == 2:
            self.mBall = self.ml_handleTargets.pop(-1)
            log.debug("|{0}| >> mBall: {1}".format(_str_func,self.mBall))              
            self.int_handleEndIdx -=1
            self.int_handleEndBaseIdx -=1
            
            
        if self.b_leverEnd:
            self.int_handleEndIdx -=1
        else:
            if not mBlock.ikEnd:
                if mBlock.buildEnd:
                    log.debug("|{0}| >> has EndJoint".format(_str_func))        
                    #self.int_handleEndIdx -=1
            elif str_ikEnd in ['foot','pad']:
                log.debug(cgmGEN.logString_msg(_str_func,'foot/pad'))
                
            elif str_ikEnd in ['tipEnd']:
                log.debug("|{0}| >> tipEnd setup...".format(_str_func))        
                if mBlock.buildEnd == 0:
                    self.b_ikNeedEnd = True
                    log.debug("|{0}| >> Need IK end joint".format(_str_func))
                        
            elif str_ikEnd == 'tipBase':
                log.debug("|{0}| >> tipEnd setup...".format(_str_func))        
                if mBlock.buildEnd == 1:
                    self.int_handleEndIdx -=1
                    self.b_cullFKEnd = True            

        
        if self.mBall:
            self.ml_fkShapeTargets.pop(-1)
        if self.mToe:
            self.ml_fkShapeTargets.pop(-1)
                    
        if str_ikEnd in ['tipCombo'] or self.b_leverEnd and self.str_ikExtendSetup not in ['aim']:
            log.debug("|{0}| >> Need Full IK chain...".format(_str_func))
            self.b_ikNeedFullChain = True
            
            if self.b_leverEnd:
                #We want a lever end extend to not go to the toe but just the lever end for now
                self.int_fullIKEndIdx = self.int_handleEndIdx +1
            else:
                self.int_fullIKEndIdx = -1
            log.debug("|{}| >> Full IK End Idx: {}".format(_str_func, self.int_fullIKEndIdx))
                
        #elif mBlock.ikEndIndex > 1:
            #log.debug("|{0}| >> Using ikEndIndex...".format(_str_func))        
            #self.int_handleEndIdx = - mBlock.ikEndIndex
        log.debug("|{0}| >> self.b_cullFKEnd: {1}".format(_str_func,
                                                            self.b_cullFKEnd))            
        log.debug("|{0}| >> self.ml_handleTargets: {1} | {2}".format(_str_func,
                                                                         len(self.ml_handleTargets),
                                                                         self.ml_handleTargets))
        
        log.debug("|{0}| >> End self.int_handleEndIdx idx: {1} | {2}".format(_str_func,self.int_handleEndIdx,
                                                                                 ml_handleJoints[self.int_handleEndIdx]))
        
        
        
        if not self.b_singleChain:
            log.debug("|{0}| >> not single chiain".format(_str_func))            
            ml_use = ml_handleJoints[:self.int_handleEndIdx]
            if len(ml_use) == 1:
                mid=0
                mMidHandle = ml_use[0]
            else:
                mid = MATH.get_midIndex(len(ml_use)) 
                mMidHandle = ml_use[mid]
            self.int_handleMidIdx = mid
        
        
        #if self.b_lever:
            #log.debug("|{0}| >> lever pop...".format(_str_func))        
            #self.int_formHandleMidIdx +=1
        
        
    
            log.debug("|{0}| >> Mid self.int_handleMidIdx idx: {1} | {2}".format(_str_func,self.int_handleMidIdx,
                                                                                 ml_handleJoints[self.int_handleMidIdx]))    
        
        
        
        if self.int_handleEndIdx ==  -1:
            self.ml_handleTargetsCulled = copy.copy(ml_handleJoints)
        else:
            self.ml_handleTargetsCulled = ml_handleJoints[:self.int_handleEndIdx+1]
            
        self.mIKEndSkinJnt = ml_handleJoints[self.int_handleEndIdx]
        
        log.debug("|{0}| >> self.ml_handleTargetsCulled: {1} | {2}".format(_str_func,
                                                                     len(self.ml_handleTargetsCulled),
                                                                     self.ml_handleTargetsCulled))
        log.debug("|{0}| >> self.mIKEndSkinJnt: {1}".format(_str_func,
                                                            self.mIKEndSkinJnt))    
        log.debug(cgmGEN._str_subLine)

        
        #Roll joints =============================================================================
        #Look for roll chains...
        log.debug("|{0}| >> Looking for rollChains...".format(_str_func))    
        _check = 0
        
        self.md_roll = {}
        self.md_rollMulti = {}
        self.ml_segHandles = []
        self.md_segHandleIndices = {}
        #self.b_segmentSetup = False
        #self.b_rollSetup = False
        #pprint.pprint(_ml_handleTargetsRaw)
        #while _check <= len(ml_handleJoints):
        
        for mHandle in self.ml_handleTargets[:-1]:
            _check = _ml_handleTargetsRaw.index(mHandle)            
            log.debug(cgmGEN.logString_sub("|{0}| >>Roll Check {1} | {2}".format(_str_func, _check, mHandle)))
            
            if mHandle not in _ml_handleTargetsRaw:
                log.debug("|{0}| >>skipping {1}".format(_str_func, mHandle))    
                continue
            
            
            mBuffer = mPrerigNull.msgList_get('rollJoints_{0}'.format(_check))
            _len = len(mBuffer)
            self.md_rollMulti[_check] = False
            
            if mBuffer:
                log.debug("|{0}| >>roll buffer: {1}".format(_str_func, _check))    
                
                mStart = _ml_handleTargetsRaw[_check]
                mEnd = False
                try:
                    mEnd = _ml_handleTargetsRaw[_check+1] 
                except:
                    log.debug("|{0}| >>fail...".format(_str_func,))                                        
                    pass
                
                if mEnd:
                    ml_roll = [mStart] + mBuffer + [mEnd]
                    
                    if mStart not in self.ml_segHandles:
                        self.ml_segHandles.append(mStart)
                        self.md_segHandleIndices[mStart] = _check
                    if mEnd not in self.ml_segHandles:
                        self.ml_segHandles.append(mEnd)
                        self.md_segHandleIndices[mEnd] = _check+1
                    
                    self.md_roll[_check] = ml_roll            
                    if _len > 0:
                        self.md_rollMulti[_check] = True
                    log.debug("|{0}| >> Roll joints found on seg: {1} | len: {2} | multi: {3}".format(_str_func,
                                                                                              _check,
                                                                                              _len,
                                                                                              self.md_rollMulti[_check]))
            else:
                log.debug("|{0}| >>no roll buffer: {1}".format(_str_func, _check))                    
                mEnd = False
                try:
                    mEnd = _ml_handleTargetsRaw[_check+1] 
                    log.debug("|{0}| >>fail...".format(_str_func,))                    
                except:pass
                
                if mEnd:
                    mStart = _ml_handleTargetsRaw[_check]
                    ml_roll = [mStart, mEnd]
                    if mStart not in self.ml_segHandles:
                        self.ml_segHandles.append(mStart)
                        self.md_segHandleIndices[mStart] = _check
                    if mEnd not in self.ml_segHandles:
                        self.ml_segHandles.append(mEnd)
                        self.md_segHandleIndices[mEnd] = _check+1
                    
                    self.md_roll[_check] = ml_roll
            
        #log.debug("|{0}| >> Segment setup: {1}".format(_str_func,self.b_segmentSetup))            
        #log.debug("|{0}| >> Roll setup: {1}".format(_str_func,self.b_rollSetup))
        pprint.pprint(self.md_roll)
        
        if self.b_leverJoint:
            log.debug("|{0}| >> lever roll remap...".format(_str_func))
            md_rollRemap = {}
            for i,v in list(self.md_roll.items()):
                md_rollRemap[i-1] = v
            self.md_roll = md_rollRemap
            
            ml_indiceRemap = {}
            for v,i in list(self.md_segHandleIndices.items()):
                ml_indiceRemap[v] = i-1
            self.md_segHandleIndices = ml_indiceRemap
            
        
        log.debug("|{0}| >> self.md_roll...".format(_str_func))    
        pprint.pprint(self.md_roll)
        log.debug(cgmGEN._str_subLine)
        
        log.debug("|{0}| >> self.ml_segHandles...".format(_str_func))        
        #pprint.pprint(self.ml_segHandles)
        log.debug(cgmGEN._str_subLine)
        
        #Squash stretch logic  =================================================================================
        log.debug("|{0}| >> Squash stretch..".format(_str_func))
        self.b_scaleSetup = mBlock.scaleSetup
        self.b_scaleSetupDynSpace = self.b_scaleSetup
        if (_LIMB_TEMP_SKIP_SCALE_SETUP_DIGIT
                and mBlock.getEnumValueString('rigSetup') == 'digit'):
            self.b_scaleSetupDynSpace = False
            log.info("|{0}| >> TEMP: digit rigSetup — scaleSetup dyn-parent / scaleSpace disabled".format(
                _str_func))
        self.b_squashSetup = False
        
        if not self.md_roll:
            log.debug("|{0}| >> No roll joints found for squash and stretch to happen".format(_str_func))
            
        else:
            
            self.d_squashStretch = {}
            self.d_squashStretchIK = {}
            
            _squashStretch = None
            if mBlock.squash:
                _squashStretch =  mBlock.getEnumValueString('squash')
                self.b_squashSetup = True
            self.d_squashStretch['squashStretch'] = _squashStretch
            
            _squashMeasure = None
            if mBlock.squashMeasure:
                _squashMeasure =  mBlock.getEnumValueString('squashMeasure')    
            self.d_squashStretch['squashStretchMain'] = _squashMeasure    
        
            _driverSetup = None
            if mBlock.ribbonAim:
                _driverSetup =  mBlock.getEnumValueString('ribbonAim')
            self.d_squashStretch['driverSetup'] = _driverSetup
            
            #self.d_squashStretch['additiveScaleEnds'] = mBlock.scaleSetup
            #self.d_squashStretch['additiveScaleEnds'] = 1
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
            if mBlock.segmentMidIKControl:
                _str_midSetup = mBlock.getEnumValueString('segmentMidIKSetup') if mBlock.hasAttr('segmentMidIKSetup') else 'none'
                if _str_midSetup == 'ribbonLive':
                    # one seg mid per roll segment — same as head neck: 1 + len(mid controls)
                    self.d_squashStretchIK['sectionSpans'] = 2
                elif MATH.is_even(mBlock.numControls):
                    self.d_squashStretchIK['sectionSpans'] = 2
                    
            if self.d_squashStretchIK:
                log.debug("|{0}| >> self.d_squashStretchIK..".format(_str_func))    
                #pprint.pprint(self.d_squashStretchIK)
            
            
            if not self.b_scaleSetup:
                pass
            
            log.debug("|{0}| >> self.b_scaleSetup: {1}".format(_str_func,self.b_scaleSetup))
            log.debug("|{0}| >> self.b_squashSetup: {1}".format(_str_func,self.b_squashSetup))
            
            log.debug(cgmGEN._str_subLine)    
        
        
        
        #Offset ============================================================================    
        self.v_offset = self.mPuppet.atUtils('get_shapeOffset') * mBlock.controlOffsetMult
        if self.str_rigSetup == 'digit':
            self.v_offset = self.v_offset * .5


        log.debug("|{0}| >> self.v_offset: {1}".format(_str_func,self.v_offset))    
        
        
        #DynParents =============================================================================
        self.UTILS.get_dynParentTargetsDat(self)
        
        
        #Rotate order and main rot axis ==============================================================
        _str_orientation = self.d_orientation['str']
        
        #mainRot axis -------------------------------------------------------------------------------
        """For twist stuff"""
        _mainAxis = ATTR.get_enumValueString(mBlock.mNode,'mainRotAxis')
        _axis = ['aim','up','out']
        if _mainAxis == 'up':
            _upAxis = 'out'
            str_mainRotAxis = _str_orientation[1]
            self.rotateOrder = "{0}{1}{2}".format(_str_orientation[0],_str_orientation[2],_str_orientation[1])
            
        else:
            _upAxis = 'up'
            str_mainRotAxis = _str_orientation[2]
            self.rotateOrder = "{0}{1}{2}".format(_str_orientation[0],_str_orientation[1],_str_orientation[2])
        
        self.v_twistUp = self.d_orientation.get('vector{0}'.format(_mainAxis.capitalize()))
        self.str_mainRotAxis = str_mainRotAxis
        log.debug("|{0}| >> twistUp | self.v_twistUp: {1}".format(_str_func,self.v_twistUp))
        log.debug("|{0}| >> Main axis | self.str_mainRotAxis: {1}".format(_str_func,self.str_mainRotAxis))
        
        
        #rotateOrder -------------------------------------------------------------------------------
        
        self.rotateOrderIK = "{2}{0}{1}".format(_str_orientation[0],_str_orientation[1],_str_orientation[2])
        
        log.debug("|{0}| >> rotateOrder | self.rotateOrder: {1}".format(_str_func,self.rotateOrder))
        log.debug("|{0}| >> rotateOrder | self.rotateOrderIK: {1}".format(_str_func,self.rotateOrderIK))
    
        log.debug(cgmGEN._str_subLine)        
        
        
    
        log.debug(cgmGEN._str_subLine)    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

@cgmGEN.Timer
def rig_skeleton(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_skeleton'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mPrerigNull = mBlock.prerigNull
    ml_jointsToConnect = []
    ml_jointsToHide = []
    ml_blendJoints = []
    ml_joints = mRigNull.msgList_get('moduleJoints')
    ml_handleJoints = mPrerigNull.msgList_get('handleJoints')
    ml_prerigHandles = mBlock.msgList_get('prerigHandles')
    ml_jointHelpers = mBlock.msgList_get('jointHelpers')
    
    self.d_joints['ml_moduleJoints'] = ml_joints
    str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')        
    
    #reload(BLOCKUTILS)
    BLOCKUTILS.skeleton_pushSettings(ml_joints,self.d_orientation['str'],
                                     self.d_module['mirrorDirection'],
                                     d_rotateOrders)#d_preferredAngles)
    
    
    log.debug("|{0}| >> rig chain...".format(_str_func))              
    ml_rigJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                           ml_joints, None ,
                                                           mRigNull,'rigJoints',
                                                           blockNames=False,
                                                           cgmType = 'rigJoint',
                                                           connectToSource = 'rig')
    #pprint.pprint(ml_rigJoints)
    
    
    #...fk chain ----------------------------------------------------------------------------------------------
    log.debug("|{0}| >> fk_chain".format(_str_func))
    #ml_fkJoints = BLOCKUTILS.skeleton_buildHandleChain(mBlock,'fk','fkJoints')
    
    
    ml_fkJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock, ml_handleJoints,
                                                          'fk',mRigNull,'fkJoints',
                                                          blockNames=False,cgmType = 'frame',
                                                          connectToSource='fk')
    ml_jointsToHide.extend(ml_fkJoints)
    
    ml_handleJointsToUse = ml_handleJoints
    
    #if self.int_handleEndIdx < -1:
        #log.debug("|{0}| >> culling extra fk joints...".format(_str_func))
        
    
    ml_fkJointsToUse = ml_fkJoints
    
    
    #...lever -------------------------------------------------------------------------------------------------
    ml_parentJoints = ml_fkJointsToUse
    
    if self.b_lever:
        log.debug("|{0}| >> Lever...".format(_str_func)+'-'*40)          
        if self.b_leverJoint:
            log.debug("|{0}| >> Lever handle joint remap...".format(_str_func))  
            
            ml_fkJointsToUse = ml_fkJoints[1:]
            ml_fkJoints[1].parent = False
            ml_rigJoints[1].parent = False
        
            mRigNull.connectChildNode(ml_rigJoints[0],'leverDirect','rigNull')
            mRigNull.connectChildNode(ml_fkJoints[0],'leverFK','rigNull')
            ml_rigJoints[0].p_parent = ml_fkJoints[0]
            
            mRigNull.msgList_connect('fkJoints', ml_fkJointsToUse,'rigNull')#connect	        
            ml_parentJoints = ml_fkJointsToUse
        else:
            log.debug("|{0}| >> Creating lever joint for rig setup...".format(_str_func))  
            #Lever...
            mLever = ml_fkJoints[0].doDuplicate(po=True)
            mLever.cgmName = '{0}_lever'.format(BLOCKUTILS.nameBase_fold(mBlock,mBlock.cgmName))#rig joint: keep block modifier in the name base
            mLever.p_parent = False
            mLever.doName()
            
            ml_jointHelpers = mBlock.msgList_get('jointHelpers',asMeta = True)
            if not ml_jointHelpers:
                raise ValueError("No jointHelpers connected")            
            
            # mLever.p_position = ml_jointHelpers[0].p_position
            ml_prerigHandles = mBlock.msgList_get('prerigHandles',asMeta = True)
            mLever.doSnapTo(ml_prerigHandles[0].mNode)
            
            JOINT.freezeOrientation(mLever.mNode)
            mRigNull.connectChildNode(mLever,'leverFK','rigNull')
        
    #Followbase ============================================================
    if self.b_followParentBank:
        log.debug("|{0}| >> followParentBank joints...".format(_str_func)+'-'*40)
        
        mFollowBase = cgmMeta.validateObjArg(mc.joint(),setClass=True)#ml_fkJointsToUse[0].doDuplicate(po=True)
        mFollowBase.p_parent = False
        mFollowBase.p_position = ml_fkJointsToUse[0].p_position
        
        
        mFollowMid = mFollowBase.doDuplicate(po=True)
        if mBlock.buildEnd == 1:
            _idxUse = -1
        else:
            _idxUse = -2
            
        #self.int_handleEndIdx
        mFollowMid.p_position = ml_jointHelpers[_idxUse].p_position
        mFollowMid.p_parent = mFollowBase        
        
        mFollowEnd = mFollowBase.doDuplicate(po=True)
        mFollowEnd.p_position = self.ml_formHandles[-1].p_position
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
    
    
    #...ik joints-------------------------------------------------------------------------------------------
    if mBlock.ikSetup:
        log.debug("|{0}| >> ikSetup on. Building blend and IK chains...".format(_str_func))  
        ml_blendJoints = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'blend','blendJoints')
        ml_ikJoints = BLOCKUTILS.skeleton_buildHandleChain(self.mBlock,'ik','ikJoints')
        
        
        if self.b_ikNeedFullChain:
            log.debug("|{0}| >> Creating full IK chain...".format(_str_func))
            if self.int_fullIKEndIdx == -1:
                _targetJoints = ml_ikJoints                
            else:
                _targetJoints = ml_ikJoints[:self.int_fullIKEndIdx+1]
            pprint.pprint(_targetJoints)
            ml_ikFullChain = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                                     _targetJoints,
                                                                     'fullChain', 
                                                                     mRigNull,
                                                                     'ikFullChainJoints',
                                                                     connectToSource = 'ikFullChain',
                                                                     cgmType = 'frame')
            
            for mJnt in ml_ikFullChain:
                mJnt.rotateOrder = 0
            """
            mEndIK = ml_prerigHandles[-1].doCreateAt('joint',setClass=True)
            mEndIK.p_parent = ml_ikFullChain[-1]
            ml_ikFullChain.append(mEndIK)
            mEndIK.rotate = 0,0,0
            
            #mOrientHelper = mBlock.orientHelper
            JOINT.orientChain(ml_ikFullChain[-2:],
                              relativeOrient=False,
                              worldUpAxis= ml_prerigHandles[-1].getAxisVector('z+'))
                              #worldUpAxis= ml_ikFullChain[-2].getAxisVector('z+'))
            """
            mRigNull.msgList_connect('ikFullChainJoints',ml_ikFullChain)
            ml_jointsToConnect.extend(ml_ikFullChain)
            
        if self.b_ikNeedEnd:
            mEndIK = ml_prerigHandles[-1].doCreateAt('joint',setClass=True)
            mEndIK.p_parent = ml_ikJoints[-1]
            ml_ikJoints.append(mEndIK)
            mEndIK.rotate = 0,0,0
            mEndIK.rename("ikEnd_jnt")
            mOrientHelper = mBlock.orientHelper            
            JOINT.orientChain(ml_ikJoints[-1:],
                             relativeOrient=False,
                             worldUpAxis= self.mVec_up)
            mRigNull.msgList_connect('ikJoints',ml_ikJoints)
            
            self.ml_handleTargetsCulled.append(mEndIK)
        
        BLOCKUTILS.skeleton_pushSettings(ml_ikJoints,self.d_orientation['str'],
                                         self.d_module['mirrorDirection'],
                                         d_rotateOrders, {})
        
        for i,mJnt in enumerate(ml_ikJoints):
            if mJnt not in [ml_ikJoints[0],ml_ikJoints[-1]]:
                log.debug("|{0}| >> preferred angle settings: {1} ...".format(_str_func,mJnt.mNode))
                _jointOrient = mJnt.jointOrient
                if not MATH.is_vector_equivalent(_jointOrient,[0,0,0]):
                    log.debug("|{0}| >> preferred angle: {1}".format(_str_func,_jointOrient))
                    mJnt.preferredAngle = _jointOrient
                else:
                    ATTR.set(mJnt.mNode,"preferredAngle{0}".format(self.str_mainRotAxis.capitalize()),10)
        
     
        ml_jointsToConnect.extend(ml_ikJoints)
        ml_jointsToHide.extend(ml_blendJoints)
        ml_parentJoints = ml_blendJoints

    #cgmGEN.func_snapShot(vars())        
    
    #Segment/Parenting -----------------------------------------------------------------------------
    ml_processed = []
    self.md_segHandleIndices
    self.ml_segHandles
    
    md_rigTargets = {}
    self.md_segHandles = {}
    ml_handles = []
    md_midHandles = {}
    
    if self.md_roll and self.str_segmentType != 'parent':#Segment stuff ===================================================================
        log.debug("|{0}| >> Segment...".format(_str_func))
        
        log.debug("|{0}| >> Handle Joints...".format(_str_func))
        log.debug("|{0}| >> Targets: {1} | {2} ".format(_str_func, self.int_handleEndIdx, ml_parentJoints))
        
        if mBlock.addLeverEnd:
            ml_targets = self.ml_handleTargets
        else:
            ml_targets = self.ml_handleTargetsCulled
            if self.b_ikNeedEnd:#...this is necessary
                ml_targets = ml_targets[:-1]
        
        # pprint.pprint(ml_targets)
        #For bezier, these are the main bezier handles
        ml_handleJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                                  ml_targets,#ml_parentJoints,#ml_parentJoints[:self.int_handleEndIdx+1],
                                                                  None, 
                                                                  mRigNull,
                                                                  'handleJoints',
                                                                  connectToSource = 'handleJoint',
                                                                  cgmType = 'handle')
        for i,mJnt in enumerate(ml_handleJoints):
            #if mJnt.hasAttr('cgmTypeModifier'):
                #ATTR.delete(mJnt.mNode,'cgmTypeModifier')
            if self.str_segmentType == 'bezier':
                mJnt.doStore('cgmTypeModifier','bezier')
                if mJnt == ml_handleJoints[-1]:
                    mJnt.p_orient = ml_handleJoints[-2].p_orient
                    JOINT.freezeOrientation(mJnt.mNode)
            else:   
                mJnt.doStore('cgmTypeModifier','seg')
            mJnt.doName()
            mJnt.parent = ml_parentJoints[i]
            
        #ml_handleJoints[-1].p_orient = ml_handleJoints[-2].p_orient
        #JOINT.freezeOrientation(ml_handleJoints[-1].mNode)      
            
        l_authoredSections = [d['rigIdx'] for d in _limb_prerig_bezier_sections(mBlock)]
        
        for i,ml_set in list(self.md_roll.items()):
            if i == -1:
                continue
            if self.str_segmentType != 'bezier':
                log.debug("|{0}| >> Segment Handles {1} ...".format(_str_func, i))#----------------------------
                    
                ml_segmentHandles = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                                            [ml_set[0],ml_set[-1]], None, 
                                                                            mRigNull,
                                                                            'segmentHandles_{0}'.format(i),
                                                                            connectToSource = 'segHandle_{0}'.format(i),
                                                                            cgmType = 'segHandle')
                log.debug("|{0}| >> created ... {1}".format(_str_func, ml_segmentHandles))#----------------------------

                ml_jointsToConnect.extend(ml_segmentHandles)
                
                self.md_segHandles[i] = ml_segmentHandles
                
                for mJnt in ml_segmentHandles:
                    mJnt.doStore('cgmTypeModifier',"seg_{0}".format(i))
                    mJnt.doName()
                    
            
                if mBlock.ikSetup:
                    for ii,mJnt in enumerate(ml_segmentHandles):
                        mJnt.parent = ml_blendJoints[ self.md_segHandleIndices[self.ml_segHandles[ii]]]
                else:
                    for ii,mJnt in enumerate(ml_segmentHandles):
                        mJnt.parent = ml_fkJointsToUse[ self.md_segHandleIndices[self.ml_segHandles[ii]]]
                        
                if mBlock.segmentMidIKControl and len(ml_set) > 2:
                    ml_segmentMidHandles = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                                                [ml_set[0],ml_set[-1]], None, 
                                                                                mRigNull,
                                                                                'segmentMidHandles_{0}'.format(i),
                                                                                connectToSource = 'segMidHandle_{0}'.format(i),
                                                                                cgmType = 'segHandle')
                    ml_jointsToConnect.extend(ml_segmentMidHandles)
                    
                    for ii,mJnt in enumerate(ml_segmentMidHandles):
                        mJnt.doStore('cgmTypeModifier',"segMid_{0}".format(i))
                        mJnt.doName()
                        # if mBlock.ikSetup:
                        #     mJnt.p_parent = ml_blendJoints[ self.md_segHandleIndices[self.ml_segHandles[ii]]]
                        # else:
                        #     mJnt.p_parent = ml_fkJointsToUse[ self.md_segHandleIndices[self.ml_segHandles[ii]]]
                        mJnt.p_parent = ml_segmentHandles[0].p_parent#...used to be i
                    
                
            #Seg chain -------------------------------------------------------------------------------------
            log.debug("|{0}| >> SegChain {1} ...".format(_str_func, i))
            ml_segmentChain = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock,
                                                                      ml_set, None, 
                                                                      mRigNull,'segJoints_{0}'.format(i),
                                                                      connectToSource = 'seg_{0}'.format(i),
                                                                      cgmType = 'segJnt')
            
            for mJnt in ml_segmentChain:
                mJnt.doStore('cgmTypeModifier',"seg_{0}".format(i))
                mJnt.doName()
                
            
            log.debug("|{0}| >> map drivers {1} ...".format(_str_func, i))            
            for ii,mJnt in enumerate(ml_set):
                mRigJoint = mJnt.getMessage('rigJoint',asMeta=True)[0]
                
                log.debug("|{0}| >> mJnt: {1} | rigJoint: {2} | segJoint: {3}".format(_str_func,
                                                                                      mJnt.p_nameShort,
                                                                                      mRigJoint.p_nameShort,
                                                                                      ml_segmentChain[ii].p_nameShort))

                
                mRigJoint.msgList_append('driverJoints',ml_segmentChain[ii].mNode, connectBack = 'drivenJoint')

            
            
            for ii,mJnt in enumerate(ml_segmentChain):
                if ii == 0:
                    continue
                mJnt.parent = ml_segmentChain[ii-1]
            
            if i in l_authoredSections:
                #The skin joint aims at the next main joint. On a bowed curve the first roll sits off that line, and
                #translate stretch and spline twist need each joint to point at its child. Done while still in world.
                JOINT.orientChain(ml_segmentChain,
                                  axisAim='{0}+'.format(self.d_orientation['str'][0]),
                                  axisUp='{0}+'.format(self.d_orientation['str'][1]),
                                  worldUpAxis=ml_set[0].getAxisVector('{0}+'.format(self.d_orientation['str'][1])),
                                  relativeOrient=False)
        
            ml_segmentChain[0].parent = ml_parentJoints[i]
            
            
            #For bezier, these are the mid bezier handles

            if mBlock.segmentMidIKControl and len(ml_set) > 2:
                log.debug("|{0}| >> Creating mid control: {1}".format(_str_func,i))  
                #Lever...
                mMidIK = ml_set[0].doDuplicate(po=True)
                _nameSet = NAMETOOLS.combineDict( ml_set[0].getNameDict(ignore=['cgmType','cgmDirection']))                    
                mMidIK.cgmName = '{0}_segMid_{1}'.format(_nameSet,i)
                mMidIK.p_parent = False
                mMidIK.doName()
            
                crv = CORERIG.create_at(create= 'curve', l_pos = [mObj.p_position for mObj in ml_set])
                
                mMidIK.p_position = CURVES.getMidPoint(crv)
                """
                mMidIK.p_position = DIST.get_average_position([ml_set[0].p_position,
                                                               ml_set[-1].p_position])"""
                mc.delete(crv)
                
            
                SNAP.aim(mMidIK.mNode, ml_set[-1].mNode, 'z+','y+','vector',
                         self.mVec_up)
                
                JOINT.freezeOrientation(mMidIK.mNode)
                
                mRigNull.connectChildNode(mMidIK,'controlSegMidIK_{0}'.format(i),'rigNull')            

            if self.str_segmentType == 'bezier':
                ml_bezier_mains = _limb_bezier_section_mains(
                    mRigNull, mBlock, i, len(ml_set))
                self.md_bezierSegMainsBySection[i] = ml_bezier_mains
                log.info(cgmGEN.logString_msg(
                    _str_func,
                    'segmentType bezier | section {0} | mains: {1}'.format(
                        i, len(ml_bezier_mains))))

        if (self.str_segmentType == 'bezier'
                and mBlock.ikSetup
                and getattr(self, 'b_squashSetup', False)):
            BEZIERIKBLOCK.squash_ik_fk_blend_segment_scale_compensate(
                self,
                ml_ikJoints=mRigNull.msgList_get('ikJoints'),
                ml_fkJoints=ml_fkJoints,
                ml_blendJoints=ml_blendJoints)

    
    #Parenting rigJoints ======================================================================
    log.debug("|{0}| >> Connecting rigJoints to drivers...".format(_str_func))
    ml_rigParents = ml_fkJoints
    if ml_blendJoints:
        ml_rigParents = ml_blendJoints
    
    for i,mJnt in enumerate(ml_rigJoints):
        log.debug("|{0}| >> RigJoint: {1} ...".format(_str_func,mJnt))
        ml_drivers = mJnt.msgList_get('driverJoints')
        
        _l = False
        _done = False
        if ml_drivers:
            log.debug("|{0}| >> ... Found special drivers: {1}".format(_str_func,ml_drivers))
            #if len(ml_drivers) == 1:
            
            if not self.b_leverEnd:
                if ml_joints[i] == self.mIKEndSkinJnt and mBlock.ikSetup and self.str_ikOrientEndTo != 'previous':#last joint
                    log.debug("|{0}| >> End joint: {1} ".format(_str_func,mJnt))
                    mJnt.p_parent = ml_blendJoints[self.int_handleEndIdx]
                else:
                    mJnt.p_parent = ml_drivers[-1]
            else:
                if ml_joints[i] == ml_joints[-1] and self.str_ikOrientEndTo != 'previous':#last joint
                    log.debug("|{0}| >> End joint: {1} ".format(_str_func,mJnt))
                    mJnt.p_parent = ml_blendJoints[-1]
                else:
                    mJnt.p_parent = ml_drivers[-1]                
            _done = True
            #else:
                #_l = [mObj.mNode for mObj in ml_drivers]

        if not _done:
            for mParent in ml_rigParents:
                if MATH.is_vector_equivalent(mParent.p_position,mJnt.p_position):
                    log.debug("|{0}| >> ... Position match: {1}".format(_str_func,mParent))
                    mJnt.parent = mParent
                    
                    #if _l:
                        #mc.pointConstraint(_l, mJnt.mNode, maintainOffset =False)
                        #mc.orientConstraint(_l, mJnt.mNode, maintainOffset = False)
                        #mc.scaleConstraint(_l, mJnt.mNode, maintainOffset = False)
                        
                    continue
                
    #Mirror if side...
    if self.d_module['mirrorDirection'] == 'Left':
        log.debug("|{0}| >> Mirror direction ...".format(_str_func))
        ml_fkAttachJoints = BUILDUTILS.joints_mirrorChainAndConnect(self, ml_fkJoints)
        ml_jointsToHide.extend(ml_fkAttachJoints)#...make sure to do this to other modules. settings get hidden on left side modules otherwise
        
        """
        ml_fkAttachJoints = BLOCKUTILS.skeleton_buildDuplicateChain(mBlock, ml_fkJoints,
                                                                    'fkAttach',mRigNull,'fkAttachJoints',
                                                                    blockNames=False,cgmType = 'frame')
        
        self.atUtils('joints_flipChainForBehavior', ml_fkJoints)
        ml_jointsToConnect.extend(ml_fkAttachJoints)
        for i,mJoint in enumerate(ml_fkAttachJoints):
            log.debug("Mirror connect: %s | %s"%(i,mJoint.p_nameShort))
            ml_fkJoints[i].connectChildNode(ml_fkAttachJoints[i],"fkAttach","rootJoint")
            #attributes.doConnectAttr(("%s.rotateOrder"%mJoint.mNode),("%s.rotateOrder"%ml_fkDriverJoints[i].mNode))
            cgmMeta.cgmAttr(ml_fkJoints[i].mNode,"rotateOrder").doConnectOut("%s.rotateOrder"%ml_fkAttachJoints[i].mNode)
            mJoint.p_parent = ml_fkJoints[i]"""
    
    if self.b_pivotSetup:
        log.debug("|{0}| >> Pivot joints...".format(_str_func))
        if self.str_ikRollSetup in ['control']:pass
        else:
            if self.mBall:
                log.debug("|{0}| >> Ball joints...".format(_str_func))
                
                mBallJointPivot = self.mBall.doCreateAt('joint',copyAttrs=True)#dup ball in place
                mBallJointPivot.parent = False
                mBallJointPivot.cgmName = 'ball'
                mBallJointPivot.addAttr('cgmType','pivotJoint')
                mBallJointPivot.doName()
                mRigNull.connectChildNode(mBallJointPivot,"pivot_ballJoint","rigNull")
                ml_jointsToConnect.append(mBallJointPivot)
                
                #if self.str_ikRollSetup not in ['control']:
                #Ball wiggle pivot
                mBallWiggleJointPivot = mBallJointPivot.doDuplicate(po = True)#dup ball in place
                mBallWiggleJointPivot.parent = False
                mBallWiggleJointPivot.cgmName = 'ballWiggle'
                mBallWiggleJointPivot.addAttr('cgmType','pivotJoint')            
                mBallWiggleJointPivot.doName()
                mRigNull.connectChildNode(mBallWiggleJointPivot,"pivot_ballWiggle","rigNull") 
                ml_jointsToConnect.append(mBallWiggleJointPivot)
                
                if not self.mToe:
                    log.debug("|{0}| >> Making toe joint...".format(_str_func))
                    mToe = mBallJointPivot.doDuplicate()
                    mToe.doSnapTo(self.mPivotHelper.pivotFront.mNode)
                    mToe.cgmName = 'toe'
                    mToe.addAttr('cgmType','pivotJoint')
                    mToe.doName()
                    mRigNull.connectChildNode(mToe,"toe_helpJoint","rigNull") 
                    mToe.p_parent = ml_ikJoints[-1]
                    ml_jointsToConnect.append(mToe)
                

    
        
    #...joint hide -----------------------------------------------------------------------------------
    for mJnt in ml_jointsToHide:
        try:mJnt.drawStyle =2
        except:mJnt.radius = .00001
            
    #...connect... 
    self.fnc_connect_toRigGutsVis( ml_jointsToConnect )        
    
    #cgmGEN.func_snapShot(vars())     
    return

@cgmGEN.Timer
def rig_digitShapes(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_digitShapes'
        log.debug("|{0}| >>  {1}".format(_str_func,self)+ '-'*80)
        
        #_str_func = '[{0}] > rig_shapes'.format(_short)
        log.debug("|{0}| >> ...".format(_str_func))  
        
        mBlock = self.mBlock
        
        str_rigSetup = ATTR.get_enumValueString(mBlock.mNode,'rigSetup')
        
        
        mRigNull = self.mRigNull
        ml_formHandles = mBlock.msgList_get('formHandles')
        ml_prerigHandleTargets = self.mBlock.atBlockUtils('prerig_getHandleTargets')
        
        ml_fkJoints = self.mRigNull.msgList_get('fkJoints')
        
        ml_ikJoints = mRigNull.msgList_get('ikJoints',asMeta=True)
        ml_blendJoints = self.mRigNull.msgList_get('blendJoints')
        
        mIKEnd = ml_prerigHandleTargets[-1]
        ml_prerigHandles = mBlock.msgList_get('prerigHandles')
        
        _side = mBlock.atUtils('get_side')
        _short_module = self.mModule.mNode
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
        str_rigSetup = ATTR.get_enumValueString(mBlock.mNode,'rigSetup')
        
        mHandleFactory = mBlock.asHandleFactory()
        mOrientHelper = mBlock.orientHelper
        
        #_size = 5
        #_size = MATH.average(mHandleFactory.get_axisBox_size(ml_prerigHandles[0].mNode))
        _jointOrientation = self.d_orientation['str']
        
        ml_joints = self.d_joints['ml_moduleJoints']
        
        #Our base size will be the average of the bounding box sans the largest
        #_bbSize = TRANS.bbSize_get(mBlock.getMessage('prerigLoftMesh')[0],shapes=True)
        #_bbSize.remove(max(_bbSize))
        #_size = MATH.average(_bbSize)
        
        _bbSize = TRANS.bbSize_get(self.mRootFormHandle.loftCurve.mNode,shapes=True)
        _size = MATH.average(_bbSize[1:])
        
        
        _offset = self.v_offset / 4.0
        
        d_directions = {'up':'y+','down':'y-','in':'x+','out':'x-'}
        str_settingsDirections = d_directions.get(mBlock.getEnumValueString('settingsDirection'),'y+')
        
        ml_fkCastTargets = self.mRigNull.msgList_get('fkAttachJoints')
        if not ml_fkCastTargets:
            ml_fkCastTargets = copy.copy(ml_fkJoints)

        #Pivots ==================================================================================
        mPivotHolderHandle = ml_formHandles[-1]
        mPivotHelper = False
        if mPivotHolderHandle.getMessage('pivotHelper'):
            mPivotHelper = mPivotHolderHandle.pivotHelper
            log.debug("|{0}| >> Pivot shapes...".format(_str_func))            
            #mBlock.atBlockUtils('pivots_buildShapes', mPivotHolderHandle.pivotHelper, mRigNull)
            
            _ikEnd = mBlock.getEnumValueString('ikEnd')
            if _ikEnd == 'wobble':
                #_l = ['center','front','spin','tilt']
                _l = ['spin','tilt','center']
                RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper, _l, mode = 'wobble')
            elif _ikEnd == 'ball':
                _l  = ['spin','tilt']
                RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper, _l, mode = 'ball')  
            else:
                RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper)

        #IK End ================================================================================
        if mBlock.ikSetup:
            log.debug("|{0}| >> ikHandle...".format(_str_func))
            """
            if mPivotHelper:
                mIKCrv = mPivotHelper.doDuplicate(po=False)
                mIKCrv.parent = False
                mShape2 = False
                for mChild in mIKCrv.getChildren(asMeta=True):
                    if mChild.cgmName == 'topLoft':
                        mShape2 = mChild.doDuplicate(po=False)
                        DIST.offsetShape_byVector(mShape2.mNode,_offset,component='cv')
    
                    mChild.delete()
    
                DIST.offsetShape_byVector(mIKCrv.mNode,_offset,component='cv')
    
                if mShape2:
                    CORERIG.shapeParent_in_place(mIKCrv.mNode, mShape2.mNode, False)
    
    
                TRANS.rotatePivot_set(mIKCrv.mNode,
                                      ml_fkJoints[self.int_handleEndIdx].p_position )"""
                
            if ml_formHandles[-1].getMessage('proxyHelper'):
                log.debug("|{0}| >> proxyHelper IK shape...".format(_str_func))
                mProxyHelper = ml_formHandles[-1].getMessage('proxyHelper',asMeta=True)[0]
                #bb_ik = mHandleFactory.get_axisBox_size(mProxyHelper.mNode)
                bb_ik = POS.get_bb_size(mProxyHelper.mNode,True,'maxFill')
                _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                ATTR.set(_ik_shape,'scale', 1.5)
                mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                #DIST.offsetShape_byVector(_ik_shape,_offset, mIKCrv.p_position,component='cv')
    
                mIKShape.doSnapTo(mProxyHelper)
                pos_ik = POS.get_bb_center(mProxyHelper.mNode)
                #SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
                #                                   'axisBox','z+',False)                
    
                mIKShape.p_position = pos_ik
                mIKCrv = self.ml_handleTargets[self.int_handleEndIdx].doCreateAt()
    
                CORERIG.shapeParent_in_place(mIKCrv.mNode, mIKShape.mNode, False)
    
                #CORERIG.match_transform(mIKShape.mNode, self.ml_handleTargets[self.int_handleEndIdx].mNode)
    
            else:
                log.debug("|{0}| >> default IK shape...".format(_str_func))
                """
                mIKFormHandle = ml_formHandles[-1]
                bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                ATTR.set(_ik_shape,'scale', 1.5)
    
                mIKCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                mIKCrv.doSnapTo(self.ml_handleTargets[self.int_handleEndIdx].mNode)
                """
                ml_curves = []
                
                if str_ikEnd == 'tipBase':
                    mIKCrv = self.ml_handleTargets[self.int_handleEndIdx].doCreateAt()
                else:
                    mIKCrv = self.ml_handleTargets[-1].doCreateAt()
                    if self.b_ikNeedEnd:
                        SNAP.go(mIKCrv.mNode,
                                ml_prerigHandles[-1].jointHelper,
                                rotation = False)
                
                if str_ikEnd == 'default':
                    mIKFormHandle = ml_formHandles[-1]
                    #bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                    bb_ik = POS.get_bb_size(mIKFormHandle.mNode,True,mode='maxFill')
                    
                    _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                    #ATTR.set(_ik_shape,'scale', 1.5)
                    
                    mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                    mIKShape.doSnapTo(mIKCrv)
                    CORERIG.shapeParent_in_place(mIKCrv.mNode, mIKShape.mNode, False)

                    
                else:
                    for mObj in ml_formHandles[-2:]:
                        mCrv = mObj.loftCurve.doDuplicate(po=False,ic=False)
                        DIST.offsetShape_byVector(mCrv.mNode,_offset, mCrv.p_position,component='cv')
                        mCrv.p_parent=False
                        for mShape in mCrv.getShapes(asMeta=True):
                            mShape.overrideDisplayType = False
                        CORERIG.shapeParent_in_place(mIKCrv.mNode, mCrv.mNode, True)
                        ml_curves.append(mCrv)
                    
                #mCrv = ml_formHandles[-1].loftCurve.doDuplicate(po=False,ic=False)
                #DIST.offsetShape_byVector(mCrv.mNode,_offset, mCrv.p_position,component='cv')
                #mCrv.p_parent=False
                #for mShape in mCrv.getShapes(asMeta=True):
                #    mShape.overrideDisplayType = False
                    
                """
                d_endPos = {}
                _str_endHandle = ml_formHandles[-1].mNode
                _str_loftCurve = mCrv.mNode
                
                pos_handle = ml_formHandles[-1].p_position
                vec_handle = MATH.get_obj_vector(_str_endHandle,'z+')
                
                for k in ['x+','x-','y+','y-','z+']:
                    pos = SNAPCALLS.get_special_pos(_str_endHandle,
                                                    'axisBox',k)
                    if k == 'z+':
                        d_endPos[k] = DIST.get_pos_by_vec_dist(pos,
                                                               vec_handle,
                                                               _offset)                        
                    else:
                        p_close = DIST.get_closest_point(pos, _str_loftCurve)[0]
                        d_endPos[k] = p_close
                
                l_crvs = []
                for k in ['x','y']:
                    p1 = d_endPos['{0}+'.format(k)]
                    p2 = d_endPos['z+']
                    pos_average = DIST.get_average_position([p1,p2])
                    vec_start = MATH.get_vector_of_two_points(pos_handle,pos_average)
                    dist_start = DIST.get_distance_between_points(pos_handle,pos_average)
                    mid_start = DIST.get_pos_by_vec_dist(pos_handle,
                                                         vec_start,
                                                         dist_start * 1.5)
                    
                    
                    p1 = d_endPos['{0}-'.format(k)]
                    pos_average = DIST.get_average_position([p1,p2])
                    vec_start = MATH.get_vector_of_two_points(pos_handle,pos_average)
                    dist_start = DIST.get_distance_between_points(pos_handle,pos_average)
                    mid_end = DIST.get_pos_by_vec_dist(pos_handle,
                                                       vec_start,
                                                       dist_start * 1.5)                    
                
                    crv = CURVES.create_fromList(posList = [d_endPos['{0}+'.format(k)],
                                                            mid_start,
                                                            d_endPos['z+'],
                                                            mid_end,
                                                            d_endPos['{0}-'.format(k)],]
                                                            )
                    l_crvs.append(crv)
                    CORERIG.shapeParent_in_place(mIKCrv.mNode, crv, False)"""
                    

                #pprint.pprint(d_endPos)
                for mCrv in ml_curves:
                    mCrv.delete()                
                    
                #CORERIG.shapeParent_in_place(mIKCrv.mNode, mCrv.mNode, False)
                
                
            
            mHandleFactory.color(mIKCrv.mNode, controlType = 'main',transparent=True)
            mIKCrv.doCopyNameTagsFromObject(ml_fkJoints[self.int_handleEndIdx].mNode,
                                            ignore=['cgmType','cgmTypeModifier'])
            mIKCrv.doStore('cgmTypeModifier','ik')
            mIKCrv.doStore('cgmType','handle')
            mIKCrv.doName()
            
            
            #mc.makeIdentity(mIKCrv.mNode, apply = True, t=0, r=0,s=1,n=0,pn=1)
            
            mHandleFactory.color(mIKCrv.mNode, controlType = 'main')        
            self.mRigNull.connectChildNode(mIKCrv,'controlIK','rigNull')#Connect            
    
    
            #Mid IK...----------------------------------------------------------------------------
            log.debug("|{0}| >> midIK...".format(_str_func))
            mKnee = ml_fkCastTargets[self.int_formHandleMidIdx].doCreateAt(setClass=True)
            #size_knee =  POS.get_bb_size(ml_formHandles[self.int_formHandleMidIdx].mNode)
            
            crv = CURVES.create_controlCurve(mKnee, shape='sphere',
                                             direction = _jointOrientation[0]+'+',
                                             sizeMode = 'fixed',
                                             size = _size/2)            
            
            
            CORERIG.shapeParent_in_place(mKnee.mNode, crv, False)
            
            mKnee.doSnapTo(ml_ikJoints[1].mNode)
    
            #Get our point for knee...
            #mKnee.p_position = self.UTILS.get_midIK_basePosOrient(self,
            #                                                      self.ml_handleTargetsCulled,False)
    
            mKnee.p_position = self.mBlock.atUtils('prerig_get_rpBasePos',self.ml_handleTargetsCulled,False)
            
            CORERIG.match_orientation(mKnee.mNode, mIKCrv.mNode)
            #mc.makeIdentity(mKnee.mNode, apply = True, t=0, r=0,s=1,n=0,pn=1)
            mHandleFactory.color(mKnee.mNode, controlType = 'sub')
    
            mKnee.doCopyNameTagsFromObject(ml_fkJoints[1].mNode,ignore=['cgmType','cgmTypeModifier'])
            mKnee.doStore('cgmAlias','midIK')            
            mKnee.doName()
    
            self.mRigNull.connectChildNode(mKnee,'controlIKMid','rigNull')#Connect
            
            #Base IK...---------------------------------------------------------------------------------
            log.debug("|{0}| >> baseIK...".format(_str_func))
        
            mIK_formHandle = self.mRootFormHandle
            #bb_ik = POS.get_bb_size(mIK_formHandle.loftCurve.mNode,True,'maxFill')
            #bb_ik = mHandleFactory.get_axisBox_size(mIK_formHandle.mNode)
            _ik_shape = CURVES.create_fromName('sphere', size = [_size,_size,_size])
            ATTR.set(_ik_shape,'scale', 1.1)
        
            mIKBaseShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
        
            mIKBaseShape.doSnapTo(mIK_formHandle)
            #pos_ik = POS.get_bb_center(mProxyHelper.mNode)
            #SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
            #                                   'axisBox','z+',False)                
        
            #mIKBaseShape.p_position = pos_ik
            mIKBaseCrv = ml_ikJoints[0].doCreateAt()
            mIKBaseCrv.doCopyNameTagsFromObject(ml_fkJoints[0].mNode,ignore=['cgmType'])
            CORERIG.shapeParent_in_place(mIKBaseCrv.mNode, mIKBaseShape.mNode, False)                            
        
            mIKBaseCrv.doStore('cgmTypeModifier','ikBase')
            mIKBaseCrv.doName()
        
            mHandleFactory.color(mIKBaseCrv.mNode, controlType = 'main',transparent=True)
        
        
            #CORERIG.match_transform(mIKBaseCrv.mNode,ml_ikJoints[0].mNode)
            mHandleFactory.color(mIKBaseCrv.mNode, controlType = 'main')        
            self.mRigNull.connectChildNode(mIKBaseCrv,'controlIKBase','rigNull')#Connect       
            
            
        #FollowParent =============================================================================
        if self.b_followParentBank:
            log.debug("|{0}| >> follow parent handle...".format(_str_func))
            ml_followParentBankJoints = mRigNull.msgList_get('followParentBankJoints')
    
            mDag = ml_followParentBankJoints[-1].doCreateAt(setClass=True)
    
            #if not bb_ik:
                #bb_ik = mHandleFactory.get_axisBox_size(ml_formHandles[-1].mNode)
    
            _ik_shape = CURVES.create_fromName('cube', size =[v*.75 for v in [_size,_size,_size]])            
            SNAP.go(_ik_shape,mDag.mNode)
    
            CORERIG.shapeParent_in_place(mDag.mNode, _ik_shape,False)
    
            mDag.doStore('cgmName',self.d_module['partName'] + '_followBank')
            BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mDag)
            mDag.doStore('cgmTypeModifier','ik')
            mDag.doName()
            mHandleFactory.color(mDag.mNode, controlType = 'sub')                
    
            self.mRigNull.connectChildNode(mDag,'controlFollowParentBank','rigNull')#            
            log.debug(cgmGEN._str_subLine)
                    
        #Cog =============================================================================
        if mBlock.getMessage('cogHelper') and mBlock.getMayaAttr('addCog'):
            log.debug("|{0}| >> Cog...".format(_str_func))
            mCogHelper = mBlock.cogHelper
    
            mCog = mCogHelper.doCreateAt(setClass=True)
            CORERIG.shapeParent_in_place(mCog.mNode, mCogHelper.shapeHelper.mNode)
    
            mCog.doStore('cgmName','cog')
            mCog.doStore('cgmAlias','cog')            
            mCog.doName()
    
            self.mRigNull.connectChildNode(mCog,'rigRoot','rigNull')#Connect
            self.mRigNull.connectChildNode(mCog,'settings','rigNull')#Connect        
    
    
        else:#Root =============================================================================
            log.debug("|{0}| >> Root...".format(_str_func))
    
            #if self.b_lever:
            #    mRootHandle = ml_prerigHandles[1]
            #else:
            mRootHandle = ml_prerigHandles[0]
                
            #mRoot = ml_joints[0].doCreateAt()
    
            mRoot = ml_joints[0].doCreateAt()
    
            _size_root =  MATH.average(POS.get_bb_size(self.mRootFormHandle.mNode)) * .75
            mRootCrv = cgmMeta.validateObjArg(CURVES.create_fromName('locatorForm', _size_root),'cgmObject',setClass=True)
            mRootCrv.doSnapTo(mRootHandle)
    
            #SNAP.go(mRootCrv.mNode, ml_joints[0].mNode,position=False)
    
            CORERIG.shapeParent_in_place(mRoot.mNode,mRootCrv.mNode, False)
            
            for a in 'cgmName','cgmDirection','cgmModifier','cgmNameRoot':
                if ATTR.get(_short_module,a):
                    ATTR.copy_to(_short_module,a,mRoot.mNode,driven='target')
            mRoot.doStore('cgmTypeModifier','root')
            mRoot.doName()
    
            mHandleFactory.color(mRoot.mNode, controlType = 'sub')
    
            self.mRigNull.connectChildNode(mRoot,'rigRoot','rigNull')#Connect
        
        #Lever =============================================================================
        if self.b_lever:            
            log.debug("|{0}| >> Lever...".format(_str_func))
            
            mLeverDirect = mRigNull.getMessageAsMeta('leverDirect')
            mLeverFK = mRigNull.getMessageAsMeta('leverFK')
            
            mLeverControlCast = mLeverDirect
            if not mLeverControlCast:
                mLeverControlCast = mLeverFK
                
            log.debug("|{0}| >> mLeverControlCast: {1}".format(_str_func,mLeverControlCast))            
            
    
            dist_lever = DIST.get_distance_between_points(ml_prerigHandles[0].p_position,
                                                          ml_prerigHandles[1].p_position)
            log.debug("|{0}| >> Lever dist: {1}".format(_str_func,dist_lever))
    
            #Dup our rig joint and move it 
            mDup = mLeverControlCast.doDuplicate(po=True)
            mDup.p_parent = mLeverControlCast
            mDup.resetAttrs()
            ATTR.set(mDup.mNode, 't{0}'.format(_jointOrientation[0]), dist_lever * .5)
    
            l_lolis = []
            l_starts = []
            
            size_loli = _size * .3
            offset_loli = _bbSize[1] + (_offset * 1.25)
            _mTar = mDup
            for axis in [str_settingsDirections]:
                pos = _mTar.getPositionByAxisDistance(axis, offset_loli)
                ball = CURVES.create_fromName('sphere',size_loli)
                mBall = cgmMeta.cgmObject(ball)
                mBall.p_position = pos
                
                SNAP.aim_atPoint(mBall.mNode,
                                 _mTar.p_position,
                                 aimAxis=_jointOrientation[0]+'+',
                                 mode = 'vector',
                                 vectorUp= _mTar.getAxisVector(_jointOrientation[0]+'-'))                
                
                mc.select(cl=True)
                p_end = DIST.get_closest_point(mDup.mNode, ball)[0]
                p_start = mDup.getPositionByAxisDistance(axis, _offset*2.0)
                l_starts.append(p_start)
                line = mc.curve (d=1, ep = [p_start,p_end], os=True)
                l_lolis.extend([ball,line])
        
            CORERIG.shapeParent_in_place(mLeverFK.mNode,l_lolis,False)
            
            ATTR.set(mDup.mNode, 't{0}'.format(_jointOrientation[0]), dist_lever * .8)            
            ml_clavShapes = BUILDUTILS.shapes_fromCast(self, 
                                                       targets= [mLeverControlCast.mNode,
                                                                 #ml_fkJoints[0].mNode],
                                                                  mDup.mNode],
                                                             aimVector= self.d_orientation['vectorOut'],
                                                             connectionPoints = 5,
                                                             f_factor=0,
                                                             offset=_offset,
                                                             mode = 'frameHandle')
            CORERIG.shapeParent_in_place(mLeverFK.mNode,
                                         ml_clavShapes[0].mNode,
                                         False,replaceShapes=False)            
            mHandleFactory.color(mLeverFK.mNode, controlType = 'main')
            mDup.delete()
            for mShape in ml_clavShapes:
                try:mShape.delete()
                except:pass
                
            #limbRoot ------------------------------------------------------------------------------
            log.debug("|{0}| >> Lever -- limbRoot".format(_str_func))
            mLimbRootHandle = ml_prerigHandles[1]
            mLimbRoot = ml_fkCastTargets[1].doCreateAt()
        
            _size_root =  MATH.average(POS.get_bb_size(self.mRootFormHandle.mNode)) * .75
            mRootCrv = cgmMeta.validateObjArg(CURVES.create_fromName('locatorForm', _size_root),'cgmObject',setClass=True)
            mRootCrv.doSnapTo(mLimbRootHandle)
        
            #SNAP.go(mRootCrv.mNode, ml_joints[0].mNode,position=False)
        
            CORERIG.shapeParent_in_place(mLimbRoot.mNode,mRootCrv.mNode, False)
        
            for a in 'cgmName','cgmDirection','cgmModifier','cgmNameRoot':
                if ATTR.get(_short_module,a):
                    ATTR.copy_to(_short_module,a,mLimbRoot.mNode,driven='target')
                    
            mLimbRoot.doStore('cgmTypeModifier','limbRoot')
            mLimbRoot.doName()
        
            mHandleFactory.color(mLimbRoot.mNode, controlType = 'sub')
        
            self.mRigNull.connectChildNode(mLimbRoot,'limbRoot','rigNull')#Connect
        
        #Settings =============================================================================
        if ml_blendJoints:
            ml_targets = ml_blendJoints
        else:
            ml_targets = ml_fkCastTargets
            
        #if self.b_lever:
            """
            log.debug("|{0}| >> Lever...".format(_str_func))
            mLeverRigJnt = mRigNull.getMessage('leverDirect',asMeta=True)[0]
            mLeverFKJnt = mRigNull.getMessage('leverFK',asMeta=True)[0]
            log.debug("|{0}| >> mLeverRigJnt: {1}".format(_str_func,mLeverRigJnt))            
            log.debug("|{0}| >> mLeverFKJnt: {1}".format(_str_func,mLeverFKJnt))            
        

            _mTar = ml_targets[0]
            _settingsSize = MATH.average(TRANS.bbSize_get(ml_formHandles[1].mNode,shapes=True))
            
            mSettingsShape = cgmMeta.validateObjArg(CURVES.create_fromName('gear',_settingsSize * .5,
                                                                           '{0}+'.format(_jointOrientation[2])),'cgmObject',setClass=True)
            
            mSettingsShape.doSnapTo(_mTar.mNode)
            d_directions = {'up':'y+','down':'y-','in':'x+','out':'x-'}
            str_settingsDirections = d_directions.get(mBlock.getEnumValueString('settingsDirection'),'y+')
            mSettingsShape.p_position = _mTar.getPositionByAxisDistance(str_settingsDirections,
                                                                        _settingsSize)
        
            SNAP.aim_atPoint(mSettingsShape.mNode,
                             _mTar.p_position,
                             aimAxis=_jointOrientation[0]+'+',
                             mode = 'vector',
                             vectorUp= _mTar.getAxisVector(_jointOrientation[0]+'-'))
        
            #mSettings = _mTar.doCreateAt(setClass=True)
        
            #mSettingsShape.parent = _mTar
            mSettings = mSettingsShape
            #CORERIG.match_orientation(mSettings.mNode, ml_targets[0].mNode)
            #CORERIG.shapeParent_in_place(mSettings.mNode,mSettingsShape.mNode,False)            
        
            #ATTR.copy_to(_short_module,'cgmName',mSettings.mNode,driven='target')
        
            #mSettings.doStore('cgmTypeModifier','settings')
            #mSettings.doName()
            #CORERIG.colorControl(mSettings.mNode,_side,'sub')
            
            CORERIG.shapeParent_in_place(mLeverFKJnt.mNode,mSettings.mNode, False, replaceShapes=True)
            mHandleFactory.color(mLeverFKJnt.mNode, controlType = 'sub')"""
            
            
        _settingsPlace = mBlock.getEnumValueString('settingsPlace')
        
        if _settingsPlace == 'cog':
            log.warning("|{0}| >> Settings. Cog option but no cog found...".format(_str_func))
            _settingsPlace = 'start'

        else:
            log.debug("|{0}| >> settings: {1}...".format(_str_func,_settingsPlace))

            if _settingsPlace == 'start':
                _mTar = ml_targets[0]
                bbSize_handle = TRANS.bbSize_get(self.mRootFormHandle.mNode,shapes=True)
            else:
                _mTar = ml_targets[self.int_handleEndIdx]
                bbSize_handle = TRANS.bbSize_get(ml_formHandles[-1].mNode,shapes=True)
            
            _settingsSize = MATH.average(bbSize_handle[1:])
            mSettingsShape = cgmMeta.validateObjArg(CURVES.create_fromName('gear',_settingsSize * .5,
                                                                           '{0}+'.format(_jointOrientation[2])),'cgmObject',setClass=True)

            mSettingsShape.doSnapTo(_mTar.mNode)
            mSettingsShape.p_position = _mTar.getPositionByAxisDistance(str_settingsDirections,
                                                                        _settingsSize)

            SNAP.aim_atPoint(mSettingsShape.mNode,
                             _mTar.p_position,
                             aimAxis=_jointOrientation[0]+'+',
                             mode = 'vector',
                             vectorUp= _mTar.getAxisVector(_jointOrientation[0]+'-'))

            #mSettings = _mTar.doCreateAt(setClass=True)
            mSettingsShape.parent = _mTar
            mSettings = mSettingsShape
            CORERIG.match_orientation(mSettings.mNode, _mTar.mNode)
            #CORERIG.shapeParent_in_place(mSettings.mNode,mSettingsShape.mNode,False)            

            ATTR.copy_to(_short_module,'cgmName',mSettings.mNode,driven='target')

            mSettings.doStore('cgmTypeModifier','settings')
            mSettings.doName()
            #CORERIG.colorControl(mSettings.mNode,_side,'sub')                
            mHandleFactory.color(mSettings.mNode, controlType = 'sub')

        self.mRigNull.connectChildNode(mSettings,'settings','rigNull')#Connect
        
        
        #FK/Ik =========================================================================================    
        log.debug("|{0}| >> Frame shape cast...".format(_str_func))
        ml_targets = [mObj.mNode for mObj in self.ml_handleTargets]
        if mBlock.buildEnd ==1:
            ml_targets.pop(-1)
            
        ml_fkShapes = self.atBuilderUtils('shapes_fromCast',
                                          offset = _offset,
                                          targets = ml_targets,
                                          connectionPoints = 5,
                                          mode = 'frameHandle')#'simpleCast')
        """
        if self.mPivotHelper:
            size_pivotHelper = POS.get_bb_size(self.mPivotHelper.mNode)
        else:
            size_pivotHelper = POS.get_bb_size(ml_formHandles[-1].mNode)
    
        
        if self.mBall:
            #_size_ball = DIST.get_distance_between_targets([self.mBall.mNode,
                        #self.mBall.p_parent])
            crv = CURVES.create_controlCurve(self.mBall.mNode, shape='circle',
                                             direction = _jointOrientation[0]+'+',
                                             sizeMode = 'fixed',
                                             size = size_pivotHelper[0])
            ml_fkShapes.append(cgmMeta.validateObjArg(crv,'cgmObject'))
    
        if self.mToe:
            #_size_ball = DIST.get_distance_between_targets([self.mToe.mNode,
            #                                                self.mToe.p_parent])
    
            crv = CURVES.create_controlCurve(self.mToe.mNode, shape='circle',
                                             direction = _jointOrientation[0]+'+',
                                             sizeMode = 'fixed',
                                             size = size_pivotHelper[0])        
            ml_fkShapes.append(cgmMeta.validateObjArg(crv,'cgmObject'))"""
    
    
        log.debug("|{0}| >> FK...".format(_str_func))    
        for i,mCrv in enumerate(ml_fkShapes):
            mJnt = ml_fkJoints[i]    
            mHandleFactory.color(mCrv.mNode, controlType = 'main')
            CORERIG.shapeParent_in_place(mJnt.mNode,mCrv.mNode, False, replaceShapes=True)

        #Direct Controls =============================================================================
        log.debug("|{0}| >> direct...".format(_str_func))                
        ml_rigJoints = self.mRigNull.msgList_get('rigJoints')
        #_size_direct = DIST.get_distance_between_targets([mObj.mNode for mObj in ml_rigJoints], average=True)        

        d_direct = {'size':_size/4}
            
        ml_directShapes = self.atBuilderUtils('shapes_fromCast',
                                              ml_rigJoints,
                                              mode ='direct',**d_direct)
                                                                                                                                                                #offset = 3
    
        for i,mCrv in enumerate(ml_directShapes):
            mHandleFactory.color(mCrv.mNode, controlType = 'sub')
            CORERIG.shapeParent_in_place(ml_rigJoints[i].mNode,mCrv.mNode, False, replaceShapes=True)
    
        for mJnt in ml_rigJoints:
            try:
                mJnt.drawStyle =2
            except:
                mJnt.radius = .00001

        
        #Handles =======================================================================================    
        ml_handleJoints = self.mRigNull.msgList_get('handleJoints')
        if ml_handleJoints:
            log.debug("|{0}| >> Found Handle joints...".format(_str_func))
            
            ml_handleShapes = self.atBuilderUtils('shapes_fromCast',
                                                  targets = [mObj.mNode for mObj in ml_handleJoints],
                                                  mode = 'limbSegmentHandle')
            
            for i,mCrv in enumerate(ml_handleShapes):
                log.debug("|{0}| >> Shape: {1} | Handle: {2}".format(_str_func,mCrv.mNode,ml_handleJoints[i].mNode ))                
                mHandleFactory.color(mCrv.mNode, controlType = 'sub')            
                CORERIG.shapeParent_in_place(ml_handleJoints[i].mNode, 
                                             mCrv.mNode, False,
                                             replaceShapes=True)            
            
            
            """
            #l_uValues = MATH.get_splitValueList(.01,.99, len(ml_handleJoints))
            ml_handleShapes = self.atBuilderUtils('shapes_fromCast',
                                                  targets = [mObj.mNode for mObj in self.ml_handleTargets],
                                                  mode ='segmentHandle')
            
            #offset = 3
            if str_ikBase == 'hips':
                mHandleFactory.color(ml_handleShapes[1].mNode, controlType = 'sub')            
                CORERIG.shapeParent_in_place(ml_handleJoints[0].mNode, 
                                             ml_handleShapes[1].mNode, False,
                                             replaceShapes=True)
                for mObj in ml_handleShapes:
                    try:mObj.delete()
                    except:pass
            else:
                for i,mCrv in enumerate(ml_handleShapes):
                    log.debug("|{0}| >> Shape: {1} | Handle: {2}".format(_str_func,mCrv.mNode,ml_handleJoints[i].mNode ))                
                    mHandleFactory.color(mCrv.mNode, controlType = 'sub')            
                    CORERIG.shapeParent_in_place(ml_handleJoints[i].mNode, 
                                                 mCrv.mNode, False,
                                                 replaceShapes=True)
                #for mShape in ml_handleJoints[i].getShapes(asMeta=True):
                    #mShape.doName()"""

        return
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

@cgmGEN.Timer
def rig_shapes(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_shapes'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)        
    #_str_func = '[{0}] > rig_shapes'.format(_short)
    self.p_scalePivot = None
    
    mBlock = self.mBlock
    bb_ik = None

    _offset = self.v_offset
    str_rigSetup = ATTR.get_enumValueString(_short,'rigSetup')
    
    log.debug("|{0}| >> Making fkShapeTargets ".format(_str_func))
    #This is from a bug that Benn reported where a prerig handle we had been using was rotated odd and throwing off the cast
    self.ml_fkShapeTargetDags = []
    for mObj in self.ml_fkShapeTargets:
        mDag = mObj.doCreateAt(setClass='cgmObject')
        self.ml_fkShapeTargetDags.append(mDag)
        
    if len(self.ml_fkShapeTargetDags)>1:
        self.ml_fkShapeTargetDags[-1].p_orient = self.ml_fkShapeTargetDags[-2].p_orient


    if str_rigSetup == 'digit':
        str_profile = mBlock.blockProfile#ATTR.get_enumValueString(_short,'blockProfile')
        #if str_profile in ['finger','thumb','toe'] and not self.b_singleChain:
            #return rig_digitShapes(self)
        
    #...get our aim vector ----------------------------------------------------------------------
    d_orients = self.d_orientation
    _castVector = mBlock.getEnumValueString('castVector')
    _aimVector = d_orients.get('vector{0}'.format(CORESTRING.capFirst(_castVector)))
    
    
    mRigNull = self.mRigNull

    ml_formHandles = mBlock.msgList_get('formHandles')
    ml_prerigHandleTargets = self.mBlock.atBlockUtils('prerig_getHandleTargets')
    ml_ikJoints = mRigNull.msgList_get('ikJoints',asMeta=True)
    ml_blendJoints = self.mRigNull.msgList_get('blendJoints')
    ml_ikFullChain = mRigNull.msgList_get('ikFullChainJoints')
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    
    ml_fkJoints = self.mRigNull.msgList_get('fkJoints')
    self.ml_fkJoints = ml_fkJoints
    
    ml_fkCastTargets = self.mRigNull.msgList_get('fkAttachJoints')
    if not ml_fkCastTargets:
        ml_fkCastTargets = copy.copy(ml_fkJoints)
        
    if ml_blendJoints:
        ml_targets = ml_blendJoints
    else:
        ml_targets = ml_fkCastTargets
        
    #ml_rollShapes = RIGSHAPES.ik_bankRollShapes(self) or []
    #mSettings = RIGSHAPES.settings(self,mBlock.getEnumValueString('settingsPlace'),ml_targets)
    #return
        
    #mIKEnd = ml_prerigHandleTargets[-1]
    ml_prerigHandles = mBlock.msgList_get('prerigHandles')
    
    _side = mBlock.atUtils('get_side')
    _short_module = self.mModule.mNode
    str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
    str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
    str_rigSetup = ATTR.get_enumValueString(mBlock.mNode,'rigSetup')
    
    mHandleFactory = mBlock.asHandleFactory()
    mOrientHelper = mBlock.orientHelper
    
    #_size = 5
    #_size = MATH.average(mHandleFactory.get_axisBox_size(ml_prerigHandles[0].mNode))
    _jointOrientation = self.d_orientation['str']
    
    ml_joints = self.d_joints['ml_moduleJoints']
    
    
    #Our base size will be the average of the bounding box sans the largest
    #_bbSize = TRANS.bbSize_get(mBlock.getMessage('prerigLoftMesh')[0],shapes=True)
    #_bbSize.remove(max(_bbSize))
    #_size = MATH.average(_bbSize)
    

    #Pivots =======================================================================================
    mPivotHolderHandle = ml_formHandles[-1]
    mPivotHelper = mPivotHolderHandle.getMessageAsMeta('pivotHelper')
    if mPivotHelper:
        log.debug("|{0}| >> Pivot shapes...".format(_str_func))            
        #mBlock.atBlockUtils('pivots_buildShapes', mPivotHolderHandle.pivotHelper, mRigNull)
        
        _ikEnd = mBlock.getEnumValueString('ikEnd')
        if _ikEnd == 'wobble':
            #_l = ['center','front','spin','tilt']
            _l = ['spin','tilt','center']
            RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper, _l, mode = 'wobble')
        elif _ikEnd == 'ball':
            _l  = ['spin','tilt']
            RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper, _l, mode = 'ballRotate')  
        else:
            RIGSHAPES.pivotShapes(self,mPivotHolderHandle.pivotHelper)

    
    #Lever =============================================================================
    if self.b_lever:
        log.debug(cgmGEN.logString_sub(_str_func, 'lever'))
        
        _ball = False
        if str_rigSetup == 'digit':
            _ball = True
            #RIGSHAPES.lever_digit(self)
            
        #mLeverControlJoint = mRigNull.getMessageAsMeta('leverDirect')
        #mLeverControlFK =  mRigNull.getMessageAsMeta('leverFK')
        #if not mLeverControlJoint:
        #    mLeverControlJoint = mLeverControlFK
        #else:
        #    mLeverControlJoint = mLeverControlJoint
        #log.debug("|{0}| >> mLeverControlJoint: {1}".format(_str_func,mLeverControlJoint))            

        mShape = RIGSHAPES.lever(self,ball=_ball)
 
            #mHandleFactory.color(mShape.mNode, controlType = 'main')        
        #CORERIG.shapeParent_in_place(mLeverControlFK.mNode,mShape.mNode, False, replaceShapes=True)
        #CORERIG.shapeParent_in_place(mLeverFKJnt.mNode,ml_clavShapes[0].mNode, False, replaceShapes=True)
        
        
        #limbRoot ------------------------------------------------------------------------------
        RIGSHAPES.limbRoot(self)

        log.debug(cgmGEN._str_subLine)
        
    

    
    if self.md_roll:#Segment stuff ===================================================================
        log.debug("|{0}| >> Checking for mid handles...".format(_str_func))
        for i in list(self.md_roll.keys()):
            mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
            log.debug("|{0}| >> Found: {1}".format(_str_func,mControlMid))
            if mControlMid and self.str_segmentType != 'bezier':
                ml_shapes = self.atBuilderUtils('shapes_fromCast',
                                                targets = mControlMid,
                                                offset = _offset,
                                                aimVector = _aimVector,
                                                mode = 'limbSegmentHandle')#'simpleCast
                CORERIG.shapeParent_in_place(mControlMid.mNode, ml_shapes[0].mNode,False)
            
                mControlMid.doStore('cgmTypeModifier','ik')
                mControlMid.doStore('cgmType','handle')
                mControlMid.doName()            
            
                mHandleFactory.color(mControlMid.mNode, controlType = 'sub')                
        
        log.debug(cgmGEN._str_subLine)
            

    
    #IK End ================================================================================
    if mBlock.ikSetup:
        log.debug("|{0}| >> ikHandle...".format(_str_func))
        _ikDefault = False
        mShape2 = False
        
        mIKOrientHelper = mBlock.ikOrientHandle
        
        if mPivotHelper:# and str_ikEnd in ['foot']:
            log.debug("|{0}| >> pivot helper...".format(_str_func))
            
            mIKShape = mPivotHelper.doDuplicate(po=False)
            mIKShape.parent = False
            #mc.makeIdentity(mIKShape.mNode,apply=True,translate =False, rotate = False, scale=True)
            mTopLoft = mPivotHelper.getMessageAsMeta('topLoft')
            if mTopLoft:
                mShape2 = mTopLoft.doDuplicate(po=False)
                DIST.offsetShape_byVector(mShape2.mNode,_offset,origin=mShape2.p_position,component='cv')                    
            #for mChild in mIKShape.getChildren(asMeta=True):
                #if mChild.getMayaAttr('cgmName') == 'topLoft':
                    #mShape2 = mChild.doDuplicate(po=False)
                    #DIST.offsetShape_byVector(mShape2.mNode,_offset,origin=mShape2.p_position,component='cv')
                #mChild.delete()

            DIST.offsetShape_byVector(mIKShape.mNode,_offset,origin=mIKShape.p_position,component='cv')
            
            if not mShape2:
                mShape2 = mIKShape.doDuplicate(po=False)
                mShape2.p_position = mShape2.getPositionByAxisDistance('y+',_offset/2)
                
            CURVES.connect([mIKShape.mNode,mShape2.mNode],5)
            #mShape2.delete()
            #CORERIG.shapeParent_in_place(mIKShape.mNode, mShape2.mNode, False)
            
            if mBlock.addLeverEnd:
                mIKCrv = ml_prerigHandles[self.int_handleEndIdx + 1].doCreateAt(setClass=True)
            else:
                mIKCrv = mIKOrientHelper.doCreateAt(setClass=1)#ml_prerigHandles[self.int_handleEndIdx].doCreateAt(setClass=True)
            CORERIG.shapeParent_in_place(mIKCrv.mNode, mIKShape.mNode, False)
            
            
            self.p_scalePivot  = mPivotHelper.p_position
            
            if mBlock.blockProfile in ['arm']:
                log.debug("|{0}| >> default IK shape...".format(_str_func))                
                mIKFormHandle = ml_formHandles[-1]
                #bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                bb_ik = POS.get_bb_size(mIKFormHandle.mNode,True,mode='maxFill')
                
                bb_ik = [v * 1.5 for v in bb_ik]
            
                _ik_shape = CURVES.create_fromName('sphere', size = bb_ik)
                SNAP.go(_ik_shape,self.ml_handleTargets[self.int_handleEndIdx].mNode)
            
                CORERIG.shapeParent_in_place(mIKCrv.mNode, _ik_shape, False)

            
            
            """
            if str_ikEnd in ['foot']:
                #Make our ikEnd -----------------------------------------------------
                log.debug("|{0}| >> IK end shape...".format(_str_func))                
                mIKFormHandle = ml_formHandles[-1]
                bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                #ATTR.set(_ik_shape,'scale', 1.5)
            
                mIKEndCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                mIKEndCrv.doSnapTo(ml_prerigHandles[self.int_handleEndIdx].mNode)
            
                mHandleFactory.color(mIKEndCrv.mNode, controlType = 'main',transparent=True)
                mIKEndCrv.doCopyNameTagsFromObject(ml_fkJoints[self.int_handleEndIdx].mNode,
                                                   ignore=['cgmType','cgmTypeModifier'])
                mIKEndCrv.doStore('cgmTypeModifier','ikEnd')
                mIKEndCrv.doStore('cgmType','handle')
                mIKEndCrv.doName()
            
                self.mRigNull.connectChildNode(mIKEndCrv,'controlIKEnd','rigNull')#Connect                                        
                """
        elif ml_formHandles[-1].getMessage('proxyHelper') and str_profile not in ['arm']:
            log.debug("|{0}| >> proxyHelper IK shape...".format(_str_func))
            mProxyHelper = ml_formHandles[-1].getMessage('proxyHelper',asMeta=True)[0]
            bb_ik = POS.get_bb_size(mProxyHelper.mNode,True,mode='maxFill')#mHandleFactory.get_axisBox_size(mProxyHelper.mNode)
            
            _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
            ATTR.set(_ik_shape,'scale', 1.5)
            mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
            #DIST.offsetShape_byVector(_ik_shape,_offset, mIKCrv.p_position,component='cv')
                            
            mIKShape.doSnapTo(mProxyHelper)
            pos_ik = POS.get_bb_center(mProxyHelper.mNode)
            #SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
            #                                   'axisBox','z+',False)                
            
            mIKShape.p_position = pos_ik
            mIKCrv = self.ml_handleTargets[self.int_handleEndIdx].doCreateAt()
            
            CORERIG.shapeParent_in_place(mIKCrv.mNode, mIKShape.mNode, False)
            
            #CORERIG.match_transform(mIKShape.mNode, self.ml_handleTargets[self.int_handleEndIdx].mNode)

        elif str_ikEnd in ['tipCombo']:# and str_ikEnd in ['foot']:
            log.debug("|{0}| >> tipCombo IK shape...".format(_str_func))                
            mIKFormHandle = ml_formHandles[-1]
            #bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
            bb_ik = POS.get_bb_size(mIKFormHandle.mNode,True,mode='maxFill')
            
            _ik_shape = CURVES.create_fromName('sphere', size = bb_ik)
            ATTR.set(_ik_shape,'scale', 2.5)
            
            mIKCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
            mIKCrv.doSnapTo(ml_prerigHandles[-1].mNode)                
            
            
            #Make our ikEnd -----------------------------------------------------
            log.debug("|{0}| >> IK end shape...".format(_str_func))                
            _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
            ATTR.set(_ik_shape,'scale', 2.5)
            """
            mIKEndCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
            mIKEndCrv.doSnapTo(self.ml_handleTargets[self.int_handleEndIdx].mNode)
        
            mHandleFactory.color(mIKEndCrv.mNode, controlType = 'main',transparent=True)
            mIKEndCrv.doCopyNameTagsFromObject(self.ml_handleTargets[self.int_handleEndIdx].mNode,
                                               ignore=['cgmType','cgmTypeModifier'])
            """
            mIKEndCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
            mIKEndCrv.doSnapTo(ml_prerigHandles[-1].mNode)
        
            mHandleFactory.color(mIKEndCrv.mNode, controlType = 'sub')
            mIKEndCrv.doCopyNameTagsFromObject(self.ml_handleTargets[self.int_handleEndIdx].mNode,
                                               ignore=['cgmType','cgmTypeModifier'])                
            
            mIKEndCrv.doStore('cgmTypeModifier','ikCombo')
            mIKEndCrv.doStore('cgmType','handle')
            mIKEndCrv.doName()
        
            self.mRigNull.connectChildNode(mIKEndCrv,'controlIKEnd','rigNull')#Connect                                        #Connect                        
        else:
            ml_curves = []
            if str_rigSetup == 'digit':
                log.debug(cgmGEN.logString_msg(_str_func, 'digit ik end'))
                if str_ikEnd == 'tipBase':
                    mIKCrv = self.ml_handleTargets[self.int_handleEndIdx].doCreateAt()
                else:
                    mIKCrv = self.ml_handleTargets[-1].doCreateAt()
                    if self.b_ikNeedEnd:
                        SNAP.go(mIKCrv.mNode,
                                ml_prerigHandles[-1].jointHelper,
                                rotation = False)
                
                if str_ikEnd == 'default':
                    mIKFormHandle = ml_formHandles[-1]
                    #bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                    bb_ik = POS.get_bb_size(mIKFormHandle.mNode,True,mode='maxFill')
                    
                    _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                    #ATTR.set(_ik_shape,'scale', 1.5)
                    
                    mIKShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                    mIKShape.doSnapTo(mIKCrv)
                    CORERIG.shapeParent_in_place(mIKCrv.mNode, mIKShape.mNode, False)

                    
                else:
                    l_join = []
                    for mObj in ml_formHandles[-2:]:
                        mCrv = mObj.loftCurve.doDuplicate(po=False,ic=False)
                        DIST.offsetShape_byVector(mCrv.mNode,_offset, mCrv.p_position,component='cv')
                        mCrv.p_parent=False
                        for mShape in mCrv.getShapes(asMeta=True):
                            mShape.overrideDisplayType = False
                        l_join.append(mCrv.mNode)
                        #ml_curves.append(mCrv)
                    newShape = CURVES.connect(l_join)
                    CORERIG.shapeParent_in_place(mIKCrv.mNode, newShape, False)
                    
            else:
                log.debug(cgmGEN.logString_msg(_str_func, 'standard IK end'))
                _ikDefault = True
                mIKFormHandle = ml_formHandles[-1]
                #bb_ik = mHandleFactory.get_axisBox_size(mIKFormHandle.mNode)
                bb_ik = POS.get_bb_size(mIKFormHandle.mNode,True,mode='maxFill')
                
                _ik_shape = CURVES.create_fromName('cube', size = bb_ik)
                #ATTR.set(_ik_shape,'scale', 1.5)
                
                mIKCrv = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)
                
                if not self.b_singleChain:
                    if mBlock.addLeverEnd:
                        mIKCrv.doSnapTo(self.ml_handleTargets[-1].mNode)
                    else:
                        mIKCrv.doSnapTo(self.ml_handleTargets[self.int_handleEndIdx].mNode)
                else:
                    mIKCrv.doSnapTo(ml_prerigHandles[-1].mNode)

        mHandleFactory.color(mIKCrv.mNode, controlType = 'main',transparent=True)
        mIKCrv.doCopyNameTagsFromObject(ml_fkJoints[self.int_handleEndBaseIdx].mNode,
                                        ignore=['cgmType','cgmTypeModifier'])
        
        mIKCrv.doStore('cgmTypeModifier','ik')
        mIKCrv.doStore('cgmType','handle')
        mIKCrv.doName()

        mc.makeIdentity(mIKCrv.mNode, apply = True, t=0, r=0,s=1,n=0,pn=1)#this needs to happen before the match orient
        CORERIG.match_orientation(mIKCrv, mBlock.ikOrientHandle.mNode)
        

        #CORERIG.match_transform(mIKCrv.mNode,ml_ikJoints[-1].mNode)
        mHandleFactory.color(mIKCrv.mNode, controlType = 'main')        
        self.mRigNull.connectChildNode(mIKCrv,'controlIK','rigNull')#Connect            
        
        """
           #mIKCrvShape = ml_fkShapes[-1].doDuplicate(po=False)
            mIKCrv = ml_ikJoints[-1].doCreateAt(setClass=True)

            CORERIG.shapeParent_in_place(mIKCrv.mNode,ml_fkShapes[-1].mNode,False)

            mHandleFactory.color(mIKCrv.mNode, controlType = 'main',transparent=True)
            mIKCrv.doCopyNameTagsFromObject(ml_fkJoints[-1].mNode,ignore=['cgmType','cgmTypeModifier'])
            mIKCrv.doStore('cgmTypeModifier','ik')
            mIKCrv.doName()

            #CORERIG.match_transform(mIKCrv.mNode,ml_ikJoints[-1].mNode)
            mHandleFactory.color(mIKCrv.mNode, controlType = 'main')        

            self.mRigNull.connectChildNode(mIKCrv,'controlIK','rigNull')#Connect
            """
        log.debug(cgmGEN._str_subLine)
        
        if not self.b_singleChain:
            #Mid IK...---------------------------------------------------------------------------------
            log.debug("|{0}| >> midIK...".format(_str_func))
            #size_knee = _offset *3.0
            #size_knee =   mBlock.UTILS.get_castSize(mBlock,self.mMidFormHandle)['max'][0]
            size_knee = MATH.average(POS.get_bb_size(self.mMidFormHandle.mNode,True)) * .75
            crv = CURVES.create_fromName('sphere',
                                          direction = 'z+',#_jointOrientation[0]+'+',
                                          size = size_knee)#max(size_knee) * 1.25)            
            
            mKnee = cgmMeta.validateObjArg(crv,setClass=True)
            #Get our point for knee...
            #mKnee.p_position = self.atBuilderUtils('get_midIK_basePosOrient',self.ml_handleTargetsCulled,False)
            mKnee.p_position = self.mBlock.atUtils('prerig_get_rpBasePos',self.ml_handleTargetsCulled,False)
            mHandleFactory.color(mKnee.mNode, controlType = 'main')
            
            mKnee.p_orient = mBlock.ikOrientHandle.p_orient
    
            mKnee.doCopyNameTagsFromObject(ml_fkJoints[1].mNode,ignore=['cgmType','cgmTypeModifier'])
            mKnee.doStore('cgmAlias','midIK')
            mKnee.doStore('cgmTypeModifier','ikPole')
            
            mKnee.doName()
    
            self.mRigNull.connectChildNode(mKnee,'controlIKMid','rigNull')#Connect
            log.debug(cgmGEN._str_subLine)
        
        #Base IK...---------------------------------------------------------------------------------
        log.debug("|{0}| >> baseIK...".format(_str_func))
        
        mIK_formHandle = self.mRootFormHandle
        #bb_ik = mHandleFactory.get_axisBox_size(mIK_formHandle.mNode)
        #bb_ik = mBlock.UTILS.get_castSize(mBlock,mIK_formHandle)['max'][0]

        bb_ik = POS.get_bb_size(mIK_formHandle.loftCurve.mNode,True,mode='maxFill')
        pprint.pprint(bb_ik)
        _ik_shape = CURVES.create_fromName('sphere', size = [x * .6 for x in bb_ik])#[v+_offset for v in bb_ik])
        #ATTR.set(_ik_shape,'scale', 1.5)

        mIKBaseShape = cgmMeta.validateObjArg(_ik_shape, 'cgmObject',setClass=True)

        mIKBaseShape.doSnapTo(mIK_formHandle)
        #pos_ik = POS.get_bb_center(mProxyHelper.mNode)
        #SNAPCALLS.get_special_pos(mEndHandle.p_nameLong,
        #                                   'axisBox','z+',False)                

        #mIKBaseShape.p_position = pos_ik
        mIKBaseCrv = ml_ikJoints[0].doCreateAt()
        mIKBaseCrv.doCopyNameTagsFromObject(ml_fkJoints[0].mNode,ignore=['cgmType'])
        CORERIG.shapeParent_in_place(mIKBaseCrv.mNode, mIKBaseShape.mNode, False)                            

        mIKBaseCrv.doStore('cgmTypeModifier','ikBase')
        mIKBaseCrv.doName()

        mHandleFactory.color(mIKBaseCrv.mNode, controlType = 'main',transparent=True)

        mHandleFactory.color(mIKBaseCrv.mNode, controlType = 'main')        
        self.mRigNull.connectChildNode(mIKBaseCrv,'controlIKBase','rigNull')#Connect
    #FollowParent =============================================================================
    if self.b_followParentBank:
        log.debug("|{0}| >> follow parent handle...".format(_str_func))
        ml_followParentBankJoints = mRigNull.msgList_get('followParentBankJoints')

        mDag = ml_followParentBankJoints[-1].doCreateAt(setClass=True)

        if not bb_ik:
            bb_ik = mHandleFactory.get_axisBox_size(ml_formHandles[-1].mNode)

        _ik_shape = CURVES.create_fromName('cube', size = bb_ik)            
        SNAP.go(_ik_shape,mDag.mNode)

        CORERIG.shapeParent_in_place(mDag.mNode, _ik_shape,False)

        mDag.doStore('cgmName',self.d_module['partName'] + '_followBank')
        BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mDag)
        mDag.doStore('cgmTypeModifier','ik')
        mDag.doName()
        mHandleFactory.color(mDag.mNode, controlType = 'sub')                

        self.mRigNull.connectChildNode(mDag,'controlFollowParentBank','rigNull')#            
        log.debug(cgmGEN._str_subLine)        
    
    
    mRoot = RIGSHAPES.rootOrCog(self)
    

    mSettings = RIGSHAPES.settings(self,mBlock.getEnumValueString('settingsPlace'),ml_targets)
        

    log.debug(cgmGEN._str_subLine)
     
    #Direct Controls...=============================================================
    RIGSHAPES.direct(self,ml_rigJoints)

    
    #Handles =======================================================================================    
    ml_handleJoints = self.mRigNull.msgList_get('handleJoints')
    if ml_handleJoints: RIGSHAPES.segment_handles(self, ml_handleJoints)                

    
    #FK/Ik ==========================================================================================    
    log.debug("|{0}| >> Frame shape cast...".format(_str_func))
    ml_targets = []
    for mObj in self.ml_handleTargets:
        mAttach = mObj.getMessageAsMeta('attachJoint')
        #if mAttach:
        ml_targets.append(mAttach or mObj)
        
    

    ml_fkShapes = self.atBuilderUtils('shapes_fromCast',
                                      #targets = [mObj.mNode for mObj in self.ml_handleTargets],
                                      targets = [mObj.mNode for mObj in self.ml_fkShapeTargetDags],
                                      aimVector = _aimVector,
                                      #targets = ml_targets,
                                      offset = _offset,
                                      mode = 'frameHandle')#limbHandle
    
    
    ml_rollShapes = RIGSHAPES.ik_bankRollShapes(self) or []
    if ml_rollShapes:
        if self.b_leverEnd:
            ml_fkShapes.append(ml_rollShapes[-1])
        else:
            mShape = ml_fkShapes.pop(-1)
            mShape.delete()                
            ml_fkShapes.extend(ml_rollShapes)

    if self.str_segmentType == 'bezier':
        log.info(cgmGEN.logString_sub(_str_func, 'segmentType bezier | segment CV shapes'))
        # ml_fkShapeTargetDags, not ml_fkCastTargets (fkAttachJoints) — nearest-shape lookup
        # indexes directly into ml_fkShapes, which is cast 1:1 from ml_fkShapeTargetDags.
        # fkAttachJoints carries an extra parent-attach entry (e.g. clavicle) that shifts
        # indices past the end of ml_fkShapes for the last handle (wrist/ankle).
        _limb_rig_shapes_bezier_segments(
            self, ml_fkShapes, self.ml_fkShapeTargetDags, mHandleFactory,
            _offset, _aimVector)
    
    log.debug("|{0}| >> FK...".format(_str_func))    
    for i,mShape in enumerate(ml_fkShapes):
        """
        if self.b_lever:
            if i == 0:
                continue
            i+=1"""
            
        """
        if mShape == ml_fkShapes[-2]:
            mIKHinge = mRigNull.getMessageAsMeta('controlIKBallHinge')
            if mIKHinge:
                CORERIG.shapeParent_in_place(mIKHinge.mNode,mShape.mNode, True,
                                             replaceShapes=True)
                mHandleFactory.color(mIKHinge.mNode, controlType = 'sub')"""
                
        if mShape == ml_fkShapes[-1]:
            if self.b_cullFKEnd:
                log.debug("|{0}| >> Last fk shape and b_cullFKEnd...".format(_str_func))                
                continue
            
        try:mJnt = ml_fkJoints[i]
        except:continue


        if mBlock.addLeverEnd and mJnt == ml_fkJoints[self.int_handleEndIdx]:#-2
            #mDag = ml_fkJoints[self.int_handleEndIdx+1].doCreateAt(setClass=True)
            mDag = ml_fkJoints[self.int_handleEndIdx].doCreateAt(setClass=True)
            mDag.p_position = ml_fkJoints[self.int_handleEndIdx+1].p_position
            CORERIG.shapeParent_in_place(mDag.mNode,mShape.mNode, True, replaceShapes=True)            
            
            mDag.p_parent = mIKCrv
            mDag.doStore('cgmName','ballRotationControl')
            mDag.doName()
            mHandleFactory.color(mDag.mNode, controlType = 'main')
        
            mRigNull.connectChildNode(mDag,'controlBallRotation','rigNull')#Connect

        mHandleFactory.color(mShape.mNode, controlType = 'main')
        #if _ikDefault:
        #    CORERIG.shapeParent_in_place(mIKCrv.mNode,mShape.mNode, True, replaceShapes=True)
        CORERIG.shapeParent_in_place(mJnt.mNode,mShape.mNode, True, replaceShapes=True)
        
    """
    if mBlock.addLeverEnd and not self.b_cullFKEnd:
        log.debug("|{0}| >> Last fk handle before toes/ball: {1}".format(_str_func,mJnt))
        ml_shapes = self.atBuilderUtils('shapes_fromCast',
                                        targets = ml_fkJoints[-1],
                                        offset = _offset,
                                        mode = 'simpleCast')#'segmentHan
            
        _fk_shape = ml_shapes[0].mNode
        mHandleFactory.color(_fk_shape, controlType = 'main')        
        CORERIG.shapeParent_in_place(ml_fkJoints[-1].mNode,_fk_shape, True, replaceShapes=True)"""
        
        
        

    if str_ikEnd in ['tipCombo']:
        CORERIG.shapeParent_in_place(mIKEndCrv.mNode,ml_fkShapes[-2].mNode, True, replaceShapes=True)
        mHandleFactory.color(mIKEndCrv.mNode, controlType = 'sub')

    for mShape in ml_fkShapes + ml_rollShapes:
        try:mShape.delete()
        except:pass
        
    for mObj in self.ml_fkShapeTargetDags:
        mObj.delete()
        
    log.debug(cgmGEN._str_subLine)

    return
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
@cgmGEN.Timer
def rig_controls(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_controls'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    ml_controlsAll = []#we'll append to this list and connect them all at the end
    mRootParent = self.mDeformNull
    mSettings = mRigNull.settings
    ml_handleJoints = mRigNull.msgList_get('handleJoints')
    
    b_cog = False
    if mBlock.getMessage('cogHelper'):
        b_cog = True
    str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
    d_controlSpaces = self.atBuilderUtils('get_controlSpaceSetupDict')    
    ml_controlsIKRO = []
        
    
    # Drivers ==============================================================================================
    log.debug("|{0}| >> Attr drivers...".format(_str_func))    
    if mBlock.ikSetup:
        log.debug("|{0}| >> Build IK drivers...".format(_str_func))
        mPlug_FKIK = cgmMeta.cgmAttr(mSettings.mNode,'FKIK',attrType='float',minValue=0,maxValue=1,lock=False,keyable=True)
    
    #>> vis Drivers ======================================================================================	
    
    if not b_cog:
        mPlug_visRoot = cgmMeta.cgmAttr(mSettings,'visRoot', value = True, attrType='bool', defaultValue = False,keyable = False,hidden = False)
        
    mPlug_visSub = self.atBuilderUtils('build_visModuleMD','visSub')
    mPlug_visDirect = self.atBuilderUtils('build_visModuleMD','visDirect')
    
    self.atBuilderUtils('build_visModuleProxy')#...proxyVis wiring

    # Connect to visModule ...
    ATTR.connect(self.mPlug_visModule.p_combinedShortName, 
                 "{0}.visibility".format(self.mDeformNull.mNode))

    
    if self.b_followParentBank:
        mPlug_followParentBankVis = cgmMeta.cgmAttr(mSettings.mNode,'visParentBank',attrType='bool', defaultValue = False,keyable = False,hidden = False)    
    log.debug(cgmGEN._str_subLine)
    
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
                                makeAimable = True)
    
    mRoot = _d['mObj']
    mRoot.masterGroup.parent = mRootParent
    ml_controlsAll.append(mRoot)
    mRootParent = mRoot#Change parent going forward...
    log.debug(cgmGEN._str_subLine)
    
        
    #Settings overall =====================================================================================
    if not b_cog:
        for mShape in mRoot.getShapes(asMeta=True):
            ATTR.connect(mPlug_visRoot.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
            
        #>> settings -------------------------------------------------------------------------------------
        log.debug("|{0}| >> Settings : {1}".format(_str_func, mSettings))
        MODULECONTROL.register(mSettings,
                               mirrorSide= self.d_module['mirrorDirection'],
                               )
        ml_controlsAll.append(mSettings)
        #ml_blendJoints = self.mRigNull.msgList_get('blendJoints')
        #if ml_blendJoints:
        #    mSettings.masterGroup.parent = ml_blendJoints[-1]
        #else:
        #    mSettings.masterGroup.parent = ml_fkJoints[-1]
        log.debug(cgmGEN._str_subLine)


    #LimbRoot -----------------------------------------------------------------------------------------
    mLimbRoot = mRigNull.getMessageAsMeta('limbRoot')
    if mLimbRoot:
        log.debug("|{0}| >> limbRoot...".format(_str_func))
        
        if not mRigNull.getMessage('limbRoot'):
            raise ValueError("No limbRoot found")
    
        mLimbRoot = mRigNull.limbRoot
        log.debug("|{0}| >> Found rigRoot : {1}".format(_str_func, mLimbRoot))
    
        _d = MODULECONTROL.register(mLimbRoot,
                                    addDynParentGroup = True,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = True)
    
        mLimbRoot = _d['mObj']
        mLimbRoot.masterGroup.parent = mRootParent
        mRootParent = mLimbRoot#Change parent going forward...
        ml_controlsAll.append(mLimbRoot)
    
    
        for mShape in mLimbRoot.getShapes(asMeta=True):
            ATTR.connect(mPlug_visRoot.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))        
        log.debug(cgmGEN._str_subLine)


    #Lever =================================================================================================
    if self.b_lever:
        #Lever ---------------------------------------------------------------------------------------        
        log.debug("|{0}| >> Lever...".format(_str_func))
        #mLeverRigJnt = mRigNull.getMessage('leverRig',asMeta=True)[0]
        mLeverFK = mRigNull.getMessage('leverFK',asMeta=True)[0]
        d_buffer = MODULECONTROL.register(mLeverFK,
                                          typeModifier='FK',
                                          mirrorSide = self.d_module['mirrorDirection'],
                                          mirrorAxis ="translateX,translateY,translateZ",
                                          makeAimable = False)        
        ml_controlsAll.append(mLeverFK)
        log.debug(cgmGEN._str_subLine)
        
        

    
    # Pivots ================================================================================================
    #if mMainHandle.getMessage('pivotHelper'):
        #log.debug("|{0}| >> Pivot helper found".format(_str_func))
    
    _ikEnd = mBlock.getEnumValueString('ikEnd')
    if _ikEnd == 'wobble':
        l_order = ['spin','tilt','center']
    elif _ikEnd == 'ball':
        l_order  = ['spin','tilt']
    else:
        l_order = ['center','front','back','left','right']
    
    for a in l_order:#This order matters
        str_a = 'pivot' + a.capitalize()
        if mRigNull.getMessage(str_a):
            log.debug("|{0}| >> Found: {1}".format(_str_func,str_a))
            
            mPivot = mRigNull.getMessage(str_a,asMeta=True)[0]
            
            if a == 'back':
                self.p_scalePivot = mPivot.p_position
                
            d_buffer = MODULECONTROL.register(mPivot,
                                              typeModifier='pivot',
                                              mirrorSide= self.d_module['mirrorDirection'],
                                              mirrorAxis="translateX,rotateY,rotateZ",
                                              makeAimable = False)
            
            mPivot = d_buffer['mObj']
            
            if _ikEnd not in ['wobble','ball']:
                if _ikEnd == 'ball' and a in ['spin','tilt']:
                    pass
                else:
                    for mShape in mPivot.getShapes(asMeta=True):
                        ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))                
            ml_controlsAll.append(mPivot)
        log.debug(cgmGEN._str_subLine)

    #FK controls =========================================================================================
    log.debug("|{0}| >> FK Controls...".format(_str_func))
    ml_fkJoints = self.mRigNull.msgList_get('fkJoints')
    
    if str_ikBase == 'hips':
        ml_fkJoints = ml_fkJoints[1:]
    
    ml_fkJoints[0].parent = mRootParent
    ml_controlsAll.extend(ml_fkJoints)
    
    for i,mObj in enumerate(ml_fkJoints):
        d_buffer = MODULECONTROL.register(mObj,
                                          mirrorSide= self.d_module['mirrorDirection'],
                                          mirrorAxis ="translateX,translateY,translateZ",
                                          makeAimable = True)
        
        mObj = d_buffer['mObj']
        if mBlock.ikSetup:
            self.atUtils('get_switchTarget', mObj, mObj.getMessage('blendJoint'))
        
    log.debug(cgmGEN._str_subLine)

    
    #ControlIK ========================================================================================
    mControlIK = False
    ml_blend = mRigNull.msgList_get('blendJoints')
    
    if mRigNull.getMessage('controlIK'):
        mControlIK = mRigNull.controlIK
        log.debug("|{0}| >> Found controlIK : {1}".format(_str_func, mControlIK))
        

        _d = MODULECONTROL.register(mControlIK,
                                    addDynParentGroup = True,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = True,
                                    **d_controlSpaces)
        
        mControlIK = _d['mObj']
        mControlIK.masterGroup.parent = mRootParent
        ml_controlsAll.append(mControlIK)
        ml_controlsIKRO.append(mControlIK)
        
        self.atUtils('get_switchTarget', mControlIK,ml_blend[self.int_handleEndBaseIdx])
                
        log.debug(cgmGEN._str_subLine)
        
        
        if self.b_legMode and mBlock.scaleSetup:
            log.info("|{0}| >> Scale Pivot setup...".format(_str_func))
            if self.p_scalePivot:                
                TRANS.scalePivot_set(mControlIK.mNode, self.p_scalePivot )                     

    #...ikBase
    mIKControlBase = mRigNull.getMessageAsMeta('controlIKBase')
    if mIKControlBase:
        log.debug("|{0}| >> Found controlBaseIK : {1}".format(_str_func, mIKControlBase))

        _d = MODULECONTROL.register(mIKControlBase,
                                    addDynParentGroup = True,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = True,
                                    **d_controlSpaces)
        
        mIKControlBase = _d['mObj']
        mIKControlBase.masterGroup.parent = mRootParent
        ml_controlsAll.append(mIKControlBase)
        ml_controlsIKRO.append(mIKControlBase)
        
        self.atUtils('get_switchTarget', mIKControlBase,ml_blend[0])
        log.debug(cgmGEN._str_subLine)
        
        #for mShape in mIKControlBase.getShapes(asMeta=True):
            #ATTR.connect(mPlug_visRoot.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
                    

        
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

    mIKControlEnd = mRigNull.getMessageAsMeta('controlIKEnd')
    if mIKControlEnd:
        log.debug("|{0}| >> Found controlIKEnd : {1}".format(_str_func, mIKControlEnd))
        
        mPlug_visIKEnd = cgmMeta.cgmAttr(mSettings.mNode,'visIKEnd',attrType='bool',lock=False,keyable=False)
        
        _d = MODULECONTROL.register(mIKControlEnd,
                                    addDynParentGroup = False,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = True,
                                    **d_controlSpaces)
                
        mIKControlEnd = _d['mObj']
        mIKControlEnd.masterGroup.parent = mRootParent
        ml_controlsAll.append(mIKControlEnd)
        ml_controlsIKRO.append(mIKControlEnd)
        
        self.atUtils('get_switchTarget', mIKControlEnd,ml_blend[self.int_handleEndIdx])
        
        
        ATTR.connect(mPlug_visIKEnd.p_combinedShortName, "{0}.visibility".format(mIKControlEnd.masterGroup.mNode))        
                
        log.debug(cgmGEN._str_subLine)
        

    mIKBallRotationControl = mRigNull.getMessageAsMeta('controlBallRotation')
    if mIKBallRotationControl:
        log.debug("|{0}| >> Found controlBallRotation : {1}".format(_str_func, mIKBallRotationControl))
        _d = MODULECONTROL.register(mIKBallRotationControl,
                                    addDynParentGroup = False,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,translateY,translateZ",
                                    makeAimable = True)
        mIKBallRotationControl = _d['mObj']
        ml_controlsAll.append(mIKBallRotationControl)
        log.debug(cgmGEN._str_subLine)
        
    
    for control in ['controlIKBall','controlIKBallHinge','controlIKToe']:
        mControl  = mRigNull.getMessageAsMeta(control)
        if mControl:
            log.debug("|{0}| >> Found {1} : {2}".format(_str_func,control, mControl))
            _d = MODULECONTROL.register(mControl,
                                        addDynParentGroup = False,
                                        mirrorSide= self.d_module['mirrorDirection'],
                                        mirrorAxis="translateX,rotateY,rotateZ",
                                        makeAimable = True)
            
            self.atUtils('get_switchTarget', mControl,mControl.blendJoint.mNode)
            
            mControl = _d['mObj']
            ml_controlsAll.append(mControl)
            log.debug(cgmGEN._str_subLine)                
        
    #>> handleJoints ==================================================================================
    if ml_handleJoints and self.str_segmentType != 'bezier':
        log.debug("|{0}| >> Found Handle Joints...".format(_str_func))
        
        ml_controlsAll.extend(ml_handleJoints)
        
        for i,mObj in enumerate(ml_handleJoints):
            d_buffer = MODULECONTROL.register(mObj,
                                              mirrorSide= self.d_module['mirrorDirection'],
                                              mirrorAxis="translateX,rotateY,rotateZ",
                                              makeAimable = False)
    
            mObj = d_buffer['instance']
            ATTR.set_hidden(mObj.mNode,'radius',True)
            
            ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.visibility".format(mObj.masterGroup.mNode))
            #for mShape in mObj.getShapes(asMeta=True):
                #ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
                
        log.debug(cgmGEN._str_subLine)
    
    #Segment stuff ===================================================================
    if self.md_roll:
        log.debug("|{0}| >> Checking for mid handles...".format(_str_func))
    
        for i in list(self.md_roll.keys()):
            mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
            log.debug("|{0}| >> found mControlMid {2} : {1}".format(_str_func,mControlMid,i))
            if mControlMid and self.str_segmentType != 'bezier':
                _d = MODULECONTROL.register(mControlMid,
                                            addDynParentGroup = True, 
                                            mirrorSide= self.d_module['mirrorDirection'],
                                            mirrorAxis="translateX,rotateY,rotateZ",
                                            makeAimable = True,
                                            **d_controlSpaces)
            
            
                mControlMid = _d['mObj']
                if ml_blend:
                    mControlMid.masterGroup.parent = ml_blend[i]
                else:
                    mControlMid.masterGroup.parent = ml_fkJoints[i]
                    
                ml_controlsAll.append(mControlMid)
                ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.visibility".format(mControlMid.masterGroup.mNode))
                
                #for mShape in mControlMid.getShapes(asMeta=True):
                    #ATTR.connect(mPlug_visSub.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
            
                #Register our snapToTarget -------------------------------------------------------------
                #self.atUtils('get_switchTarget', mControlMid,ml_blend[ MATH.get_midIndex(len(ml_blend))])        

        log.debug(cgmGEN._str_subLine)

    if self.str_segmentType == 'bezier':
        ml_fkJoints = mRigNull.msgList_get('fkJoints')
        _limb_rig_controls_bezier_segment(
            self, mRigNull, ml_controlsAll, ml_blend, ml_fkJoints,
            d_controlSpaces, mPlug_visSub)

    #>> Direct Controls ====================================================================================
    log.debug("|{0}| >> Direct controls...".format(_str_func))
    
    ml_rigJoints = self.mRigNull.msgList_get('rigJoints')
    ml_controlsAll.extend(ml_rigJoints)
    
    for i,mObj in enumerate(ml_rigJoints):
        d_buffer = MODULECONTROL.register(mObj,
                                          typeModifier='direct',
                                          mirrorSide= self.d_module['mirrorDirection'],
                                          mirrorAxis="translateX,rotateY,rotateZ",
                                          makeAimable = False)

        mObj = d_buffer['instance']
        ATTR.set_hidden(mObj.mNode,'radius',True)        
        if mObj.hasAttr('cgmIterator'):
            ATTR.set_hidden(mObj.mNode,'cgmIterator',True)        
            
        for mShape in mObj.getShapes(asMeta=True):
            ATTR.connect(mPlug_visDirect.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))
    log.debug(cgmGEN._str_subLine)
    
    #controlFollowParentBank -----------------------------------------------------------------------
    mControlFollowParentBank = mRigNull.getMessageAsMeta('controlFollowParentBank')
    if mControlFollowParentBank:
        log.debug("|{0}| >> controlFollowParentBank...".format(_str_func)+'-'*40)
        log.debug("|{0}| >> Found rigRoot : {1}".format(_str_func, mControlFollowParentBank))
    
        _d = MODULECONTROL.register(mControlFollowParentBank,
                                    addDynParentGroup = False,
                                    mirrorSide= self.d_module['mirrorDirection'],
                                    mirrorAxis="translateX,rotateY,rotateZ",
                                    makeAimable = False)
    
        mControlFollowParentBank = _d['mObj']

        ml_controlsAll.append(mControlFollowParentBank)
    
    
        for mShape in mControlFollowParentBank.getShapes(asMeta=True):
            ATTR.connect(mPlug_followParentBankVis.p_combinedShortName, "{0}.overrideVisibility".format(mShape.mNode))        
        log.debug(cgmGEN._str_subLine)    

    log.debug("|{0}| >> Closeout...".format(_str_func)+'-'*40)

    mHandleFactory = mBlock.asHandleFactory()
    for mCtrl in ml_controlsAll:
        ATTR.set(mCtrl.mNode,'rotateOrder',self.rotateOrder)
        ml_pivots = mCtrl.msgList_get('spacePivots')
        if ml_pivots:
            log.debug("|{0}| >> Coloring spacePivots for: {1}".format(_str_func,mCtrl))
            for mPivot in ml_pivots:
                mHandleFactory.color(mPivot.mNode, controlType = 'sub')
                ml_controlsAll.append(mPivot)
                mPivot.constraintGroup.p_parent = self.d_module['mMasterNull'].spacePivotsGroup
                
        if mCtrl.hasAttr('radius'):
            ATTR.set(mCtrl.mNode,'radius',0)

    for mCtrl in ml_controlsIKRO:
        ATTR.set(mCtrl.mNode,'rotateOrder',self.rotateOrderIK)
    
    #ml_controlsAll = self.atBuilderUtils('register_mirrorIndices', ml_controlsAll)
    mRigNull.msgList_connect('controlsAll',ml_controlsAll)
    mRigNull.moduleSet.extend(ml_controlsAll)
    #self.atBuilderUtils('check_nameMatches', ml_controlsAll)

    if self.str_segmentType == 'bezier':
        _limb_bezier_connect_control_msglists(self, mRigNull)
    
    return 
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


@cgmGEN.Timer
def rig_segments(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_segments'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    #ml_segJoints = mRigNull.msgList_get('segmentJoints')
    mModule = self.mModule
    mRoot = mRigNull.rigRoot
    mPrerigNull = mBlock.prerigNull

    mRootParent = self.mConstrainNull
    ml_handleJoints = mRigNull.msgList_get('handleJoints')
    ml_blendJoints = mRigNull.msgList_get('blendJoints')
    if not ml_blendJoints:
        ml_blendJoints = mRigNull.msgList_get('fkJoints')
    
    ml_prerigHandleJoints = mPrerigNull.msgList_get('handleJoints')
    _jointOrientation = self.d_orientation['str']
    
    
    if not ml_handleJoints and not self.md_roll:
        log.debug("|{0}| >> No segment setup...".format(_str_func))
        
        if mBlock.scaleSetup:
            log.debug("|{0}| >> Scale setup found. Resolving rig joints...".format(_str_func))
            
            for mJnt in ml_rigJoints:
                mParent = mJnt.masterGroup.getParent(asMeta=True)
                mScaleParent = mParent.getMessageAsMeta('scaleJoint')
                if mScaleParent:
                    mJnt.masterGroup.p_parent=mScaleParent            
        return True    
    
    if ml_handleJoints:
        log.debug("|{0}| >> Handle Joints...".format(_str_func))
        
        for i,mHandle in enumerate(ml_handleJoints):
            log.debug("|{0}| >> {1}...".format(_str_func,mHandle))
            
    
    _type = self.str_segmentType
    
    
    ml_segHandlesProcessed = []
    
        
    if self.md_roll:
        log.debug("|{0}| >> Segments...".format(_str_func))
        
        _settingsControl = None
        if mBlock.squashExtraControl:
            _settingsControl = mRigNull.settings.mNode

        _extraSquashControl = mBlock.squashExtraControl


        _d_ribbonShare = {'connectBy':'constraint',
                          'extendEnds':True,
                          'settingsControl':_settingsControl,
                          'moduleInstance':mModule}
        _d_ribbonShare.update(BLOCKSHARE.squash_stretch_ik_share_kwargs(self.d_squashStretch))

        #mMasterCurve.p_parent = mRoot
        
        
        l_rollKeys = list(self.md_roll.keys())
        l_rollKeys.sort()
        if -1 in l_rollKeys:
            l_rollKeys.remove(-1)

        _extra_inflate_control = BEZIERIKBLOCK.block_squash_inflate_control(mBlock)
        if (_type == 'bezier'
                and _extra_inflate_control
                and _limb_bezier_volume_squash_active(mBlock)):
            _cnt, _starts = _limb_bezier_inflate_slide_global_spec(
                mRigNull, l_rollKeys)
            self._limbBezierInflateSlideGlobalCount = _cnt
            self._limbBezierInflateSlideGlobalStarts = _starts

        if _type == 'bezier':
            self.d_limbBezierStretchBySection = {}
            
        for i in l_rollKeys:

            
            log.debug("|{0}| >> Segment {1}".format(_str_func,i))

            if _type == 'bezier':
                _limb_rig_segments_bezier_section(
                    self, i, mRigNull, mBlock, mModule, ml_blendJoints,
                    l_rollKeys, _d_ribbonShare)
                continue

            ml_segHandles = mRigNull.msgList_get('segmentHandles_{0}'.format(i))
            ml_segMidHandles = mRigNull.msgList_get('segmentMidHandles_{0}'.format(i))
            mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
            
            log.debug("|{0}| >> Segment handles...".format(_str_func,i))
            #pprint.pprint(ml_segHandles)
            
            #Parent these to their handles ------------------------------------------------
            try:ml_segHandles[0].parent = ml_handleJoints[i]
            except Exception as err:
                log.error(err)
                continue                
            try:ml_segHandles[-1].parent = ml_handleJoints[i+1]
            except Exception as err:#...if we don't have a target end we're not processing this
                log.error(err)
                continue
            
            ml_segHandlesProcessed.extend([ml_handleJoints[i],ml_handleJoints[i+1]])
            
            for mJnt in ml_segHandles:
                mJnt.segmentScaleCompensate = False
                
            if ml_segMidHandles:
                for iii,mJnt in enumerate(ml_segMidHandles):
                    mJnt.segmentScaleCompensate = False
                    mJnt.p_parent = ml_segHandles[iii].p_parent
            
            #Setup the aim blends ---------------------------------------------------------
            log.debug("|{0}| >> Aim segmentHandles: {1}".format(_str_func,i))            
            for ii,mSegHandle in enumerate(ml_segHandles):
                log.debug("|{0}| >> Handle: {1} | {2}".format(_str_func,mSegHandle.p_nameShort, ii))            
                mParent = mSegHandle.getParent(asMeta=1)
                idx_parent = ml_handleJoints.index(mParent)
                mBlendParent = ml_blendJoints[idx_parent]
                mBlendParentsParent = ml_blendJoints[idx_parent-1]
                
                if mParent == ml_handleJoints[0]:
                    #First handle ================================================================
                    log.debug("|{0}| >> First handle...".format(_str_func))
                    _aimForward = ml_handleJoints[idx_parent+1].p_nameShort
                    
                    
                    #Stable aim ---------------------------------------------------------------
                    log.debug("|{0}| >> Stable/Aim...".format(_str_func))                    
                    log.debug("|{0}| >> blendParent: {1} ".format(_str_func,mBlendParent))
                    
                    log.debug("|{0}| >> Stable up...".format(_str_func))
                    mStableUp = mBlendParent.doCreateAt()
                    
                    mLimbRoot = mRigNull.getMessageAsMeta('limbRoot')
                    if mLimbRoot:
                        mStableUp.p_parent = mLimbRoot
                    else:
                        mStableUp.p_parent = mRoot
                    mStableUp.doStore('cgmName',mSegHandle)                
                    mStableUp.doStore('cgmTypeModifier','stable')
                    mStableUp.doStore('cgmType','upObj')
                    mStableUp.doName()
                    
                    #orient contrain one channel
                    mc.orientConstraint(mBlendParent.mNode, mStableUp.mNode,
                                        maintainOffset = True,
                                        skip = [_jointOrientation[0], _jointOrientation[1]])
                    
                    
                    mAimStable = mSegHandle.doCreateAt()
                    mAimStable.p_parent = mBlendParent
                    mAimStable.doStore('cgmName',mSegHandle)                
                    mAimStable.doStore('cgmTypeModifier','stableStart')
                    mAimStable.doStore('cgmType','aimer')
                    mAimStable.doName()
                    
                    #...driver setup rotateOrder
                    if mBlock.getEnumValueString('mainRotAxis') == 'up':
                        _defaultStable = 'zxy'
                    else:
                        _defaultStable = 'xyz'
                        
                    mAttr = cgmMeta.cgmAttr(mParent, 'roStableUp', keyable=True, attrType = 'enum',
                                    enum='xyz:yzx:zxy:xzy:yxz:zyx',
                                    hidden=False, value = _defaultStable)
                    mAttr.doConnectOut("{}.rotateOrder".format(mStableUp.mNode))
                    ATTR.set_default(mParent.mNode, 'roStableUp', _defaultStable)
                    #....--------------------------------------------------------------------------
                    
                    mAimFollow = mSegHandle.doCreateAt()
                    mAimFollow.p_parent = mBlendParent
                    mAimFollow.doStore('cgmName',mSegHandle)                
                    mAimFollow.doStore('cgmTypeModifier','follow')
                    mAimFollow.doStore('cgmType','aimer')
                    mAimFollow.doName()                    
                    mAimFollow.rotateOrder = self.rotateOrder
                    
                    mc.aimConstraint(_aimForward, mAimFollow.mNode, maintainOffset = True,
                                     aimVector = [0,0,1], upVector = [0,1,0], 
                                     worldUpObject = mBlendParent.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = [0,1,0])
                    
                    mc.aimConstraint(_aimForward, mAimStable.mNode, maintainOffset = True,
                                     aimVector = [0,0,1], upVector = [0,1,0], 
                                     worldUpObject = mStableUp.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = [0,1,0])                    
                    
                    
                    const = mc.orientConstraint([mAimStable.mNode,mAimFollow.mNode],
                                                mParent.masterGroup.mNode, maintainOffset = False)[0]
                
                    d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mParent.mNode,
                                                                          'stable_{0}'.format(i)],
                                                                         [mParent.mNode,'resRootFollow_{0}'.format(i)],
                                                                         [mParent.mNode,'resAimFollow_{0}'.format(i)],
                                                                         keyable=True)
                
                    targetWeights = mc.orientConstraint(const,q=True,
                                                        weightAliasList=True,
                                                        maintainOffset=True)
                
                    #Connect                                  
                    d_blendReturn['d_result1']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[0]))
                    d_blendReturn['d_result2']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[1]))
                    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
                    d_blendReturn['d_result2']['mi_plug'].p_hidden = True
                    
                    
                    if ml_segMidHandles:
                        mc.aimConstraint(mControlMid.mNode, ml_segMidHandles[ii].mNode,
                                         maintainOffset = True,#True
                                         aimVector = [0,0,1], upVector = self.v_twistUp,#upVector = [0,1,0], 
                                         worldUpObject = mSegHandle.mNode,
                                         worldUpType = 'objectrotation', 
                                         worldUpVector = [0,1,0])
                        
                   
                    
                    
                elif mParent == ml_handleJoints[-1]:
                    log.debug("|{0}| >> Last handles...".format(_str_func))
                    _aimBack = ml_handleJoints[idx_parent-1].p_nameShort
                    
                    
                    
                    
                    mFollow = mSegHandle.doCreateAt()
                    mFollow.doStore('cgmName',mSegHandle)                
                    mFollow.doStore('cgmTypeModifier','follow')
                    mFollow.doStore('cgmType','driver')
                    mFollow.doName()

                    mFollow.p_parent = mBlendParent
                    mc.xform(mFollow.mNode,rotateOrder=self.rotateOrder,p=True)
                    
                    TRANS.aim(mFollow.mNode, _aimBack,
                              '{}-'.format(self.d_orientation['str'][0]),
                              '{}+'.format(self.d_orientation['str'][1]),'vector',
                              ml_handleJoints[idx_parent-1].getAxisVector('{}+'.format(self.d_orientation['str'][1])))
                    
                    
                    #mFollow.p_orient = ml_handleJoints[-2].p_orient
                    
                
                    mAimBack = mFollow.doCreateAt()
                    mAimBack.p_parent = mBlendParent
                    mAimBack.doStore('cgmName',mSegHandle)                                
                    mAimBack.doStore('cgmTypeModifier','back')
                    mAimBack.doStore('cgmType','aimer')
                    mAimBack.doName()
                    #mAimBack.p_orient = ml_handleJoints[-2].p_orient
                    mc.xform(mAimBack.mNode,rotateOrder=self.rotateOrder,p=True)
                    
                    log.debug("|{0}| >> Stable up...".format(_str_func))
                    mStableUp = mSegHandle.doCreateAt()#mBlendParent.doCreateAt()
                    mStableUp.p_parent = mBlendParent.mNode
                    mStableUp.doStore('cgmName',mSegHandle)                
                    mStableUp.doStore('cgmTypeModifier','stableEnd')
                    mStableUp.doStore('cgmType','upObj')
                    mStableUp.rotateOrder = 0#...thing we have to have this to xyz to work right
                    mStableUp.doName()
                    #mStableUp.p_orient = ml_handleJoints[-2].p_orient
                    
                    mc.orientConstraint(mBlendParent.mNode, mStableUp.mNode,
                                        maintainOffset = True,
                                        skip = [_jointOrientation[2], _jointOrientation[1]])
                    
                    #mc.pointConstraint(mBlendParent.mNode,mStableUp.mNode)
                    mConstrain = mStableUp.doGroup(True,asMeta=True,typeModifier = 'orient')
                    mStableUp.p_parent = False
                    mc.orientConstraint(mBlendParentsParent.mNode, mConstrain.mNode,
                                        maintainOffset = False)
                    mStableUp.p_parent = mConstrain
                    mWorldUp = _limb_segment_end_back_aimer_world_up_node(
                        mBlock, mStableUp, ml_handleJoints, idx_parent)
                    mc.aimConstraint(_aimBack, mAimBack.mNode, maintainOffset = False,
                                     aimVector = [0,0,-1], upVector = self.v_twistUp,#[-1,0,0], 
                                     worldUpObject = mWorldUp.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)#[-1,0,0])
                
                

                    const = mc.orientConstraint([mFollow.mNode,mAimBack.mNode],
                                                mParent.masterGroup.mNode,
                                                maintainOffset = False)[0]
                
                    d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mParent.mNode,
                                                                          'followRoot_{0}'.format(i)],
                                                                         [mParent.mNode,'resRootFollow_{0}'.format(i)],
                                                                         [mParent.mNode,'resAimFollow_{0}'.format(i)],
                                                                         keyable=True)
                
                    targetWeights = mc.orientConstraint(const,q=True,
                                                        weightAliasList=True,
                                                        maintainOffset=True)
                
                    #Connect                                  
                    d_blendReturn['d_result1']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[0]))
                    d_blendReturn['d_result2']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[1]))
                    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
                    d_blendReturn['d_result2']['mi_plug'].p_hidden = True
                    
                    
                    
                    if not self.b_extraHandles and self.b_pivotSetup == True:
                        log.debug("|{0}| >> Turning on followRoot for proper parenting with no end joint".format(_str_func))
                        ATTR.set_default(mParent.mNode,'followRoot_{0}'.format(i),1.0)
                        ATTR.set(mParent.mNode,'followRoot_{0}'.format(i),1.0)

                    
                    if ml_segMidHandles:
                        mc.aimConstraint(mControlMid.mNode, ml_segMidHandles[ii].mNode,
                                         maintainOffset = True,
                                         aimVector = [0,0,-1], upVector = self.v_twistUp,#[-1,0,0], 
                                         worldUpObject = mSegHandle.mNode,
                                         worldUpType = 'objectrotation', 
                                         worldUpVector = self.v_twistUp)#[-1,0,0])
                    
                else:#Reg handle...
                    log.debug("|{0}| >> Reg handle...".format(_str_func))                                        
                    _aimForward = ml_handleJoints[idx_parent+1].p_nameShort
                    _aimBack = ml_handleJoints[idx_parent-1].p_nameShort
                    
                    
                    log.debug("|{0}| >> Blend handles | forward: {1} | back: {2}".format(_str_func,_aimForward,_aimBack))
                    
                    mAimForward = mSegHandle.doCreateAt()
                    mAimForward.p_parent = mSegHandle.p_parent
                    mAimForward.doStore('cgmName',mSegHandle)                
                    mAimForward.doStore('cgmTypeModifier','forward')
                    mAimForward.doStore('cgmType','aimer')
                    mAimForward.doName()
                    mc.xform(mAimForward.mNode,rotateOrder=self.rotateOrder,p=True)
                
                    mAimBack = mSegHandle.doCreateAt()
                    #mAimBack.p_parent = mSegHandle.p_parent
                    mAimBack.p_parent  = mBlendParentsParent
                    mc.pointConstraint(mSegHandle.mNode, mAimBack.mNode, maintainOffset = True)
                    
                    mAimBack.doStore('cgmName',mSegHandle)                                
                    mAimBack.doStore('cgmTypeModifier','back')
                    mAimBack.doStore('cgmType','aimer')
                    mAimBack.doName()
                    mc.xform(mAimBack.mNode,rotateOrder=self.rotateOrder,p=True)
                
                    mc.aimConstraint(_aimForward, mAimForward.mNode, maintainOffset = False,
                                     aimVector = [0,0,1], upVector = self.v_twistUp,#[0,1,0], 
                                     worldUpObject = mParent.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)
                    
                    mc.aimConstraint(_aimBack, mAimBack.mNode, maintainOffset = False,
                                     aimVector = [0,0,-1], upVector = self.v_twistUp,#[0,1,0], 
                                     worldUpObject = mParent.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)                
                    
                    if ii == 0:
                        const = mc.orientConstraint([mAimBack.mNode,mAimForward.mNode], mSegHandle.mNode, maintainOffset = False)[0]
                    else:
                        const = mc.orientConstraint([mAimForward.mNode, mAimBack.mNode], mSegHandle.mNode, maintainOffset = False)[0]
                        
                    
                    ATTR.set(const,'interpType',2)
                    
                    d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mParent.mNode,
                                                                          'curveSeg_{0}'.format(i)],
                                                                         [mParent.mNode,'resRootFollow_{0}'.format(i)],
                                                                         [mParent.mNode,'resAimFollow_{0}'.format(i)],
                                                                         keyable=True)
                    
                    targetWeights = mc.orientConstraint(const,q=True,
                                                        weightAliasList=True,
                                                        maintainOffset=True)
                
                    #Connect                                  
                    d_blendReturn['d_result1']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[0]))
                    d_blendReturn['d_result2']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[1]))
                    d_blendReturn['d_result1']['mi_plug'].p_hidden = True
                    d_blendReturn['d_result2']['mi_plug'].p_hidden = True
                
                    #mHandle.parent = mAimGroup#...parent back
                
                    #if mHandle in [ml_handleJoints[0],ml_handleJoints[-1]]:
                    #    mHandle.followRoot = 1
                    #else:
                    #    mHandle.followRoot = .5                    
            
                    if ml_segMidHandles:
                        #mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
                        _d = {'worldUpObject' : mParent.mNode,
                              'worldUpType' : 'objectrotation',
                              'upVector':self.v_twistUp,#[0,1,0],
                              'worldUpVector' : self.v_twistUp}
                        
                        if ii == 0:
                            _d['aimVector'] = [0,0,1]
                        else:
                            _d['aimVector'] = [0,0,-1]
                        
                        mc.aimConstraint(mControlMid.mNode,
                                         ml_segMidHandles[ii].mNode,
                                         maintainOffset = False,**_d)
                        
                    #Orient the handle to the half of the prev an this one
                    const = mc.orientConstraint([ml_blendJoints[idx_parent-1].mNode,ml_blendJoints[idx_parent].mNode], mParent.masterGroup.mNode, maintainOffset = False)[0]
                    
                    
            #Seg handles -------------------------------------------------------------------
            ml_segJoints = mRigNull.msgList_get('segJoints_{0}'.format(i))
            log.debug("|{0}| >> Segment joints...".format(_str_func,i))
            #pprint.pprint(ml_segJoints)
            
            for mJnt in ml_segJoints:
                mJnt.drawStyle = 2
                ATTR.set(mJnt.mNode,'radius',0)
            
            ml_influences = []
            if ml_segMidHandles:
                ml_influences.extend(ml_segMidHandles)
            else:
                ml_influences.extend(ml_segHandles)
            
            
            #Mid Ik... -----------------------------------------------------------------------------            
            _str_midSetup = mBlock.getEnumValueString('segmentMidIKSetup') if mBlock.hasAttr('segmentMidIKSetup') else 'none'
            if mControlMid and _str_midSetup != 'none':
                log.debug("|{0}| >> Mid IK {1} follow setup | segmentMidIKSetup: {2}...".format(
                    _str_func, i, _str_midSetup))
                
                ml_trackHandles = ml_handleJoints[i:i + 2]
                RIGFRAME.limb_segment_mid(self,
                                          mControlMid,
                                          ml_segHandles,
                                          i,
                                          mRoot,
                                          ml_trackHandles=ml_trackHandles)
                
                if self.b_squashSetup and _str_midSetup in ['ribbon', 'ribbonLive']:
                    mc.scaleConstraint([mObj.mNode for mObj in ml_segHandles],
                                       mControlMid.masterGroup.mNode,
                                       maintainOffset=True)
            
            # segmentMidIKControl: mid still drives segment ribbon / helpers; setup enum is follow mode only
            if mControlMid and mBlock.segmentMidIKControl:
                ml_influences.insert(1, mControlMid)
                
            #Segment... --------------------------------------------------------------------------------------------
            log.debug("|{0}| >> Segment {1} setup {2}".format(_str_func,i,_type))
            #reload(IK)
            #mSurf = IK.ribbon([mObj.mNode for mObj in ml_rigJoints], baseName = mBlock.cgmName, connectBy='constraint', msgDriver='masterGroup', moduleInstance = mModule)
            
            
            #Trying something new...
            res_segScale = self.UTILS.get_blockScale(self,'segMeasure_{0}'.format(i),ml_segJoints)
            mPlug_masterScale = res_segScale[0]
            mMasterCurve = res_segScale[1]
            self.fnc_connect_toRigGutsVis( mMasterCurve )

            #mMasterCurve.p_parent = ml_blendJoints[i]#mRoot#ml_blendJoints[i]
            '''Add this when working on setupAimScale'''
            mMasterCurve.p_parent = ml_blendJoints[i].getMessageAsMeta('scaleJoint') or ml_blendJoints[i] #mRoot
            
            _d = {'jointList':[mObj.mNode for mObj in ml_segJoints],
                  'baseName' : "{0}_seg_{1}".format(ml_blendJoints[i].cgmName,i),
                  'masterScalePlug':mPlug_masterScale,
                  'paramaterization':mBlock.getEnumValueString('ribbonParam'),                            
                  'influences':[mHandle.mNode for mHandle in ml_influences],
                  'skipAim': mBlock.squashSkipAim,
                  }            
            
            if i == l_rollKeys[0]:
                _d['squashFactorMode'] = 'midPeak'
            elif i == l_rollKeys[-1]:
                _d['squashFactorMode'] = 'blendDown'
            else:
                _d['squashFactorMode'] = 'max'
                
            
            
            _d.update(_d_ribbonShare)
            
            if _type in ['linear','curve']:
                #reload(IK)
                _d['parentDeformTo'] = ml_blendJoints[i].getMessageAsMeta('scaleJoint') or ml_blendJoints[i]
                _d['setupAim'] = 1
                _d['setupAimScale'] = (self.str_segmentStretchBy == 'scale')

                if i == l_rollKeys[-1] and not self.b_extraHandles:
                    log.debug("|{0}| >> Last segment, buildEnd dag attachEndToInfluence = on".format(_str_func))                    
                    _d['attachEndToInfluence'] = True
                    
                _l_segJoints = _d['jointList']
                _ml_segTmp = cgmMeta.asMeta(_l_segJoints)
                pprint.pprint(_d)
                
                IK.curve(**_d)
                

                
                if i == l_rollKeys[-1]:
                    if not _ml_segTmp[-1].rigJoint.masterGroup.getConstraintsTo(typeFilter='scale'):
                        mc.scaleConstraint(_ml_segTmp[-1].mNode,
                                           _ml_segTmp[-1].rigJoint.masterGroup.mNode,
                                           #skip='z',
                                           maintainOffset = 1)
                    

            else:
                _d['parentDeformTo'] = ml_blendJoints[i]
                _d['setupAimScale'] = (self.str_segmentStretchBy == 'scale')
                _d['liveSurface'] = _type == 'ribbonLive'
                
                pprint.pprint(_d)
                IK.ribbon(**_d)
            
                ml_segJoints[0].parent = ml_blendJoints[i]
                    
                if self.b_squashSetup:
                    for mJnt in ml_segJoints:
                        mJnt.segmentScaleCompensate = False
                        if mJnt == ml_segJoints[0]:
                            continue
                        mJnt.p_parent = ml_blendJoints[i]
                
                    for mJnt in ml_handleJoints:
                        mJnt.segmentScaleCompensate = False
                    
                    
                    
            

            
            
        #segmentHandles_{0}

        if _type == 'bezier' and ml_handleJoints:
            _limb_bezier_rigjoint_scale_from_seg_drivers(self, ml_rigJoints)
            _limb_rig_segments_bezier_handle_aims(
                self, mRigNull, mRoot, mBlock, ml_handleJoints, ml_blendJoints,
                l_rollKeys, _jointOrientation)

        if (_type == 'bezier'
                and getattr(self, 'b_scaleSetup', False)
                and BEZIERIKBLOCK.block_squash_inflate_control(mBlock)):
            d_stretchBySection = getattr(self, 'd_limbBezierStretchBySection', None) or {}
            m_settings = mRigNull.getMessageAsMeta('settings')
            log.info(cgmGEN.logString_msg(
                _str_func,
                'inflate direct parents | sections:{0} plugs:{1} | squashInflate default:{2}'.format(
                    len(d_stretchBySection),
                    sum(len((d or {}).get('l_inflateDirectPlugs') or [])
                        for d in d_stretchBySection.values()),
                    ATTR.get_default(m_settings.mNode, 'squashInflate')
                    if m_settings and m_settings.hasAttr('squashInflate')
                    else None)))
            _limb_bezier_inflate_parent_direct_controls(
                self, mRigNull, ml_blendJoints, l_rollKeys)

        #
        #Edge cases =====================================================================
        if self.mBall:
            mBallHingeControl = mRigNull.getMessageAsMeta('controlIKBallHinge')
            if mBallHingeControl:
                log.debug(cgmGEN.logString_msg(_str_func,"Ball Hinge Control.."))
                mRigJoint = ml_rigJoints[self.int_handleEndBaseIdx]
                mc.delete(mRigJoint.getConstraintsTo())
                mRigJoint.masterGroup.p_parent = ml_blendJoints[self.int_handleEndBaseIdx]
        
        elif not self.mToe and not self.b_extraHandles:
            #...no roll setups end not following the segment handles
            for key,v in list(self.md_rollMulti.items()):
                if not v:
                    #try:self.md_roll[key][-1].rigJoint.masterGroup.p_parent = self.md_segHandles[key][-1].p_parent
                    try:
                        pass
                    except:
                        pass
        
        if self.b_squashSetup and _type != 'bezier':
            log.debug("|{0}| >> Final squash stretch stuff...".format(_str_func))
            '''Need to probably skip this in some cases'''
            if not self.str_segmentStretchBy == 'scale':
                for mJnt in ml_rigJoints[:self.int_handleEndIdx]:
                    ml_drivers = mJnt.msgList_get('driverJoints')
                    if ml_drivers:
                        log.debug("|{0}| >> Found drivers".format(_str_func))
                        #mJnt.masterGroup.p_parent = mRigNull
                        mc.scaleConstraint([mObj.mNode for mObj in ml_drivers],#ml_drivers[-1].mNode,#[mObj.mNode for mObj in ml_drivers],
                                           mJnt.masterGroup.mNode,
                                           #skip='z',
                                           maintainOffset=True)
                    
                    
        for mHandle in ml_handleJoints:
            mParent = mHandle.masterGroup.getParent(asMeta=True)
            mScaleParent = mParent.getMessageAsMeta('scaleJoint')
            if mScaleParent:
                mHandle.masterGroup.p_parent=mScaleParent
                
    #if _type in ['linear','curve']:

    if _type == 'bezier':
        return

    for mHandle in ml_handleJoints:
        if mHandle not in ml_segHandlesProcessed:
            
            if mHandle == ml_handleJoints[-1]:
                if mBlock.addBall or mBlock.addLeverEnd:
                    continue
                
            log.debug("|{0}| >> Not in processed: {1}...".format(_str_func,mHandle))
            
            mSource = mHandle.sourceJoint
            mRigJoint = mHandle.rigJoint
            
            idx = ml_handleJoints.index(mHandle)
            
            try:
                mTarget = ml_handleJoints[idx+1]
            
                _d_aim = {'worldUpType' : 'objectrotation',
                          'upVector':self.v_twistUp,#[0,1,0],
                          'aimVector':[0,0,1],
                          'worldUpObject':mHandle.mNode,
                          'worldUpVector' : self.v_twistUp}                    
            except:
                mTarget = ml_handleJoints[idx-1]
                _d_aim = {'worldUpType' : 'objectrotation',
                          'upVector':self.v_twistUp,#[0,1,0],
                          'aimVector':[0,0,-1],
                          'worldUpObject':mHandle.mNode,
                          'worldUpVector' : self.v_twistUp}                          
            
            mc.aimConstraint(mTarget.mNode,
                             mRigJoint.masterGroup.mNode,
                             maintainOffset = True,**_d_aim)                                 
            mc.pointConstraint(mHandle.mNode,
                               mRigJoint.masterGroup.mNode,
                               maintainOffset = True)
            
            
            if self.b_scaleSetup:
                _scale = mc.scaleConstraint(mHandle.mNode,
                                            mRigJoint.masterGroup.mNode,
                                            maintainOffset = 1)
                
        
        

            
            
            

    return

    
    
    if self.b_segmentSetup:
        raise NotImplementedError('Not done here Josh')
    
    else:#Roll setup
        log.debug("|{0}| >> Roll setup".format(_str_func))
        
        for i,mHandle in enumerate(ml_prerigHandleJoints):
            mHandle.rigJoint.masterGroup.parent = ml_handleJoints[i]
            
            ml_rolls = self.md_roll.get(i)
            if ml_rolls:
                mSeg = ml_rolls[0].getMessageAsMeta('segJoint')
                
                mc.pointConstraint([ml_handleJoints[i].mNode,ml_handleJoints[i+1].mNode], mSeg.mNode)
                mc.orientConstraint([ml_handleJoints[i].mNode,ml_handleJoints[i+1].mNode], 
                                    mSeg.mNode, skip = [_jointOrientation[1],_jointOrientation[2]])
                mc.scaleConstraint([ml_handleJoints[i].mNode,ml_handleJoints[i+1].mNode], mSeg.mNode)
                
                
                ml_rolls[0].rigJoint.masterGroup.parent = mSeg.mNode
    return


    
@cgmGEN.Timer
def rig_frame(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_rigFrame'.format(_short)
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    if self.b_singleChain:
        return rig_frameSingle(self)
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mRootParent = self.mConstrainNull
    
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    ml_fkJoints = mRigNull.msgList_get('fkJoints')
    ml_handleJoints = mRigNull.msgList_get('handleJoints')
    ml_baseIKDrivers = mRigNull.msgList_get('baseIKDrivers')
    ml_blendJoints = mRigNull.msgList_get('blendJoints')
    ml_formHandles = mBlock.msgList_get('formHandles')
    mPlug_globalScale = self.d_module['mPlug_globalScale']
    mRoot = mRigNull.rigRoot
    ml_ikFullChain = mRigNull.msgList_get('ikFullChainJoints')

    
    b_cog = False
    if mBlock.getMessage('cogHelper'):
        b_cog = True
        
    str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
    str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
    str_rigSetup = mBlock.getEnumValueString('rigSetup')

    #Changing targets - these change based on how the setup rolls through
    #mIKHandleDriver = mIKControl#...this will change with pivot
    mIKControl = mRigNull.getMessageAsMeta('controlIK')                
    mIKHandleDriver = mIKControl
    
    mIKControlEnd = mRigNull.getMessageAsMeta('controlIKEnd')
    if mIKControlEnd:
        log.debug("|{0}| >> mIKControlEnd ...".format(_str_func))
        mIKHandleDriver = mIKControlEnd
        mIKControlEnd.masterGroup.p_parent =mIKControl
        
    mPivotResultDriver = mIKControl
    
    #Pivot Driver =======================================================================================
    mPivotHolderHandle = ml_formHandles[-1]
    if mPivotHolderHandle.getMessage('pivotHelper'):
        log.debug("|{0}| >> Pivot setup initial".format(_str_func))
        
        if str_ikEnd == 'ball':
            mPivotResultDriver = mBlock.pivotHelper.pivotBall.doCreateAt()
        else:
            if str_rigSetup == 'digit':
                mPivotDriverHandle = ml_formHandles[-2]
            else:
                mPivotDriverHandle = mPivotHolderHandle
            mPivotResultDriver = mPivotDriverHandle.doCreateAt()

        _part = self.d_module['partName']
        mPivotResultDriver.addAttr('cgmName','{0}_pivotResult'.format(_part))
        mPivotResultDriver.addAttr('cgmType','driver')
        mPivotResultDriver.doName()
        
        mPivotResultDriver.addAttr('cgmAlias', '{0}_PivotResult'.format(_part))
        mIKHandleDriver = mPivotResultDriver
        
        if mIKControlEnd:
            mIKControlEnd.masterGroup.p_parent = mPivotResultDriver
        
        
        mRigNull.connectChildNode(mPivotResultDriver,'pivotResultDriver','rigNull')#Connect
    
    
    if mBlock.addLeverEnd:
        log.debug("|{0}| >> Quad setup...".format(_str_func))            
        mIKBallRotationControl = mRigNull.getMessageAsMeta('controlBallRotation')
        mIKHandleDriver = mIKBallRotationControl
        
    #Lever ===========================================================================================
    if self.b_lever:
        log.debug("|{0}| >> Lever setup | main".format(_str_func))            
        #mLeverRigJnt = mRigNull.getMessage('leverRig',asMeta=True)[0]
        mLeverFK = mRigNull.leverFK
        mLeverFK.masterGroup.p_parent = mRoot#mRootParent
        mLeverDirect = mRigNull.getMessageAsMeta('leverDirect')
        
        if mLeverDirect:
            log.debug("|{0}| >> Lever rig aim".format(_str_func))
            
            mBaseLoc = mLeverDirect.doLoc()
            mAimLoc = mLeverDirect.doLoc()
            _str_tmp = mLeverDirect.p_nameBase
            mBaseLoc.rename("{0}_baseLoc".format(_str_tmp))
            mAimLoc.rename("{0}_aimLoc".format(_str_tmp))
            
            for mLoc in mBaseLoc,mAimLoc:
                mLoc.p_parent = mLeverDirect.masterGroup
                
            mOrientGroup = mLeverDirect.doGroup(True,asMeta=True,typeModifier = 'orient')
            
            if ml_blendJoints:
                mLeverTarget = ml_blendJoints[0]
            else:
                mLeverTarget = ml_fkJoints[0]
                
            mc.aimConstraint(mLeverTarget.mNode,
                             mAimLoc.mNode,
                             maintainOffset = True, weight = 1,
                             aimVector = self.d_orientation['vectorAim'],
                             upVector = self.d_orientation['vectorUp'],
                             worldUpVector = self.d_orientation['vectorUp'],
                             worldUpObject = mLeverFK.mNode,
                             worldUpType = 'objectRotation' )
            
            #Attribute ----------------------
            const = mc.orientConstraint([mAimLoc.mNode,mBaseLoc.mNode],
                                        mOrientGroup.mNode, maintainOffset = True)[0]
        
        
            d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mLeverFK.mNode,'aim'],
                                                                 [mLeverFK.mNode,'resultRootFollow'],
                                                                 [mLeverFK.mNode,'resultAimFollow'],
                                                                 keyable=True)
        
            targetWeights = mc.orientConstraint(const,q=True, weightAliasList=True,maintainOffset=True)
        
            #Connect                                  
            d_blendReturn['d_result1']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[0]))
            d_blendReturn['d_result2']['mi_plug'].doConnectOut('%s.%s' % (const,targetWeights[1]))
            d_blendReturn['d_result1']['mi_plug'].p_hidden = True
            d_blendReturn['d_result2']['mi_plug'].p_hidden = True            
            
            ATTR.set_default(mLeverFK.mNode, 'aim', 1.0)
            mLeverFK.aim = 1.0
            #mLeverFK.aim = .5        
            
            self.fnc_connect_toRigGutsVis( mAimLoc )
            
    
        log.debug("|{0}| >> Lever setup | LimbRoot".format(_str_func))            
        if not mRigNull.getMessage('limbRoot'):
            raise ValueError("No limbRoot found")
    
        mLimbRoot = mRigNull.limbRoot
        log.debug("|{0}| >> Found limbRoot : {1}".format(_str_func, mLimbRoot))
        mRoot = mLimbRoot

    
                    
    
    #>> Build IK ======================================================================================
    if mBlock.ikSetup:
        _ikSetup = mBlock.getEnumValueString('ikSetup')
        log.debug("|{0}| >> IK Type: {1}".format(_str_func,_ikSetup))    
        if not mRigNull.getMessage('rigRoot'):
            raise ValueError("No rigRoot found")
        if not mRigNull.getMessage('controlIK'):
            raise ValueError("No controlIK found")
        
        mIKControl = mRigNull.controlIK
        mSettings = mRigNull.settings
        ml_ikJoints = mRigNull.msgList_get('ikJoints')
        mPlug_FKIK = cgmMeta.cgmAttr(mSettings.mNode,'FKIK',attrType='float',lock=False,keyable=True)
        _jointOrientation = self.d_orientation['str']

        
        #>>> Setup a vis blend result
        mPlug_FKon = cgmMeta.cgmAttr(mSettings,'result_FKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
        mPlug_IKon = cgmMeta.cgmAttr(mSettings,'result_IKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
    
        NODEFACTORY.createSingleBlendNetwork(mPlug_FKIK.p_combinedName,
                                             mPlug_IKon.p_combinedName,
                                             mPlug_FKon.p_combinedName)
        
        #IK...
        mIKGroup = mRoot.doCreateAt()
        mIKGroup.doStore('cgmTypeModifier','ik')
        mIKGroup.doName()
        
        mRigNull.connectChildNode(mIKGroup,'ikGroup','rigNull')#Connect
        
        mPlug_IKon.doConnectOut("{0}.visibility".format(mIKGroup.mNode))
        
        mIKGroup.parent = mRoot
        mIKControl.masterGroup.parent = mIKGroup
        
        mIKControlBase = mRigNull.getMessageAsMeta('controlIKBase')
        
        if mIKControlBase:
            log.debug("|{0}| >> Found controlBaseIK : {1}".format(_str_func, mIKControlBase))            
            mIKControlBase.masterGroup.p_parent = mIKGroup
            
        
        ml_ikJoints[0].parent = mIKGroup            
        
        mStart = ml_ikJoints[0]
        mEnd = ml_ikJoints[self.int_handleEndIdx]
        _start = ml_ikJoints[0].mNode
        _end = ml_ikJoints[self.int_handleEndIdx].mNode

        """
        mIKControlBase = False
        if mRigNull.getMessage('controlIKBase'):
            mIKControlBase = mRigNull.controlIKBase
            
            if str_ikBase == 'hips':
                mIKControlBase.masterGroup.parent = mRoot
            else:
                mIKControlBase.masterGroup.parent = mIKGroup
                
        else:#Spin Group
            #=========================================================================================
            log.debug("|{0}| >> spin setup...".format(_str_func))
        
            #Make a spin group
            mSpinGroup = mStart.doGroup(False,False,asMeta=True)
            mSpinGroup.doCopyNameTagsFromObject(self.mModule.mNode, ignore = ['cgmName','cgmType'])	
            mSpinGroup.addAttr('cgmName','{0}NoFlipSpin'.format(self.d_module['partName']))
            mSpinGroup.doName()
        
            mSpinGroup.parent = mRoot
        
            mSpinGroup.doGroup(True,True,typeModifier='zero')
        
            #Setup arg
            mPlug_spin = cgmMeta.cgmAttr(mIKControl,'spin',attrType='float',keyable=True, defaultValue = 0, hidden = False)
            mPlug_spin.doConnectOut("%s.r%s"%(mSpinGroup.mNode,_jointOrientation[0]))
            """
        
        if _ikSetup in ['rp','spring']:
            log.debug("|{0}| >> rp setup...".format(_str_func,_ikSetup))
            mIKMid = mRigNull.controlIKMid
            
            res_ikScale = self.UTILS.get_blockScale(self,
                                                    '{0}_ikMeasure'.format(self.d_module['partName'],),
                                                    self.ml_handleTargetsCulled)
            mPlug_masterScale = res_ikScale[0]
            mMasterCurve = res_ikScale[1]
            mMasterCurve.p_parent = mRoot
            self.fnc_connect_toRigGutsVis( mMasterCurve )
            mMasterCurve.dagLock(True)
            
            #Unparent the children from the end while we set stuff up...
            ml_end_children = mEnd.getChildren(asMeta=True)
            if ml_end_children:
                for mChild in ml_end_children:
                    mChild.parent = False
                    
            
            #Build the IK ---------------------------------------------------------------------
            #reload(IK)
            if mIKControlEnd and str_ikEnd in ['tipCombo']:
                mMainIKControl = mIKControlEnd
            else:
                mMainIKControl = mIKControl
            
            _d_ik= {'globalScaleAttr':mPlug_masterScale.p_combinedName,#mPlug_globalScale.p_combinedName,
                    'stretch':'translate',
                    'lockMid':True,
                    'rpHandle':mIKMid.mNode,
                    'nameSuffix':'ik',                    
                    'baseName':'{0}_ikRP'.format(self.d_module['partName']),
                    'controlObject':mMainIKControl.mNode,
                    'moduleInstance':self.mModule.mNode}
            
            if _ikSetup == 'rp':
                _d_ik['solverType'] = 'ikRPsolver'
            else:
                _d_ik['solverType'] = 'ikSpringSolver'
                
                
            d_ikReturn = IK.handle(_start,_end,**_d_ik)
            mIKHandle = d_ikReturn['mHandle']
            ml_distHandlesNF = d_ikReturn['ml_distHandles']
            mRPHandleNF = d_ikReturn['mRPHandle']
            
            if _d_ik['solverType'] == 'ikSpringSolver':
                ml_ikJoints[0].p_parent = RIGFRAME.get_moduleScaleNoTransformGroup(self,mRoot)
            
            
            #>>>Parent IK handles -----------------------------------------------------------------
            log.debug("|{0}| >> parent ik dat...".format(_str_func))
            
            mIKHandle.parent = mIKHandleDriver.mNode#handle to control	
            for mObj in ml_distHandlesNF[:-1]:
                mObj.parent = mRoot
            ml_distHandlesNF[-1].parent = mIKHandleDriver.mNode#handle to control
            ml_distHandlesNF[1].parent = mIKMid
            ml_distHandlesNF[1].t = 0,0,0
            ml_distHandlesNF[1].r = 0,0,0
            
            if mIKControlBase:
                ml_distHandlesNF[0].parent = mIKControlBase
            
            #>>> Fix our ik_handle twist at the end of all of the parenting
            IK.handle_fixTwist(mIKHandle,_jointOrientation[0])#Fix the twist
            
            
            if mIKControlEnd:
                mIKEndDriver = mIKControlEnd
            else:
                mIKEndDriver = mIKControl
                
                if ml_end_children:
                    for mChild in ml_end_children:
                        mChild.parent = mEnd                
                
                #mc.scaleConstraint([mIKControl.mNode],
                #                    ml_ikJoints[self.int_handleEndIdx].mNode,
                #                    maintainOffset = True)                
                #if mIKControlBase:
                    #ml_ikJoints[0].parent = mRigNull.controlIKBase
                
                #if mIKControlBase:
                    #mc.pointConstraint(mIKControlBase.mNode, ml_ikJoints[0].mNode,maintainOffset=True)
                    
                
            #Make a spin group ===========================================================
            mSpinGroup = mStart.doGroup(False,False,asMeta=True)
            mSpinGroup.doCopyNameTagsFromObject(self.mModule.mNode, ignore = ['cgmName','cgmType'])	
            mSpinGroup.addAttr('cgmName','{0}NoFlipSpin'.format(self.d_module['partName']))
            BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mSpinGroup)
            mSpinGroup.doName()
            ATTR.set(mSpinGroup.mNode, 'rotateOrder', _jointOrientation)
            
            
            mSpinGroup.parent = mIKGroup
            mSpinGroup.doGroup(True,True,typeModifier='zero')
            mSpinGroupAdd = mSpinGroup.doDuplicate()
            
            mSpinGroupAdd.doStore('cgmTypeModifier','addSpin')
            mSpinGroupAdd.doName()
            mSpinGroupAdd.p_parent = mSpinGroup
            
            if mIKControlBase:
                mc.pointConstraint(mIKControlBase.mNode, mSpinGroup.mNode,maintainOffset=True)
            
            #Setup arg
            #mPlug_spin = cgmMeta.cgmAttr(mIKControl,'spin',attrType='float',keyable=True, defaultValue = 0, hidden = False)
            #mPlug_spin.doConnectOut("%s.r%s"%(mSpinGroup.mNode,_jointOrientation[0]))

            mSpinTarget = mIKControl
                
            if mBlock.ikRPAim:
                mc.aimConstraint(mSpinTarget.mNode, mSpinGroup.mNode, maintainOffset = False,
                                 aimVector = [0,0,1], upVector = [0,1,0], 
                                 worldUpType = 'none')
            else:
                mc.aimConstraint(mSpinTarget.mNode, mSpinGroup.mNode, maintainOffset = False,
                                 aimVector = [0,0,1], upVector = [0,1,0], 
                                 worldUpObject = mSpinTarget.mNode,
                                 worldUpType = 'objectrotation', 
                                 worldUpVector = self.v_twistUp)
            
            mPlug_spinMid = cgmMeta.cgmAttr(mSpinTarget,'spinMid',attrType='float',defaultValue = 0,keyable = True,lock=False,hidden=False)	
            
            if self.d_module['direction'] and self.d_module['direction'].lower() == 'right':
                str_arg = "{0}.r{1} = -{2}".format(mSpinGroupAdd.mNode,
                                                   _jointOrientation[0].lower(),
                                                   mPlug_spinMid.p_combinedShortName)
                log.debug("|{0}| >> Right knee spin: {1}".format(_str_func,str_arg))        
                NODEFACTORY.argsToNodes(str_arg).doBuild()
            else:
                mPlug_spinMid.doConnectOut("{0}.r{1}".format(mSpinGroupAdd.mNode,_jointOrientation[0]))
                
            mSpinGroup.dagLock(True)
            mSpinGroupAdd.dagLock(True)
            
            #>>> mBallRotationControl
            mIKBallRotationControl = mRigNull.getMessageAsMeta('controlBallRotation')
            
            if mIKBallRotationControl:# and str_ikEnd not in ['tipCombo']:
                mBallOrientGroup = cgmMeta.validateObjArg(mIKBallRotationControl.doGroup(True,False,asMeta=True,typeModifier = 'orient'),'cgmObject',setClass=True)
                ATTR.set(mBallOrientGroup.mNode, 'rotateOrder', _jointOrientation)
                
                mLocBase = mIKBallRotationControl.doCreateAt()
                mLocAim = mIKBallRotationControl.doCreateAt()
                                   
                mLocAim.doStore('cgmTypeModifier','extendedIK')
                mLocBase = mIKBallRotationControl.doCreateAt()
                
                mLocBase.doName()
                mLocAim.doName()
                
                if self.str_ikExtendSetup == 'aim':
                    mLocAim.p_parent = mIKBallRotationControl.masterGroup
                    
                    mAimTarget = mIKControlBase
                    _direction = self.d_module.get('direction', False)
                    if _direction and _direction.lower() == 'left':
                        v_aim = [0,0,1]
                    else:
                        v_aim = [0,0,-1]
                        
                    mc.aimConstraint(mAimTarget.mNode, mLocAim.mNode, maintainOffset = True,
                                     aimVector = v_aim, upVector = [0,1,0], 
                                     worldUpObject = mSpinGroupAdd.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)
                    
                else:
                    mLocAim.p_parent = ml_ikFullChain[-1]
                    
                mLocBase.p_parent = mIKBallRotationControl.masterGroup

                
                const = mc.orientConstraint([mLocAim.mNode,mLocBase.mNode],
                                            mBallOrientGroup.mNode, maintainOffset = True)[0]
                                
                d_blendReturn = NODEFACTORY.createSingleBlendNetwork([mIKControl.mNode,
                                                                      'extendIK'],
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
                
                
                mBallOrientGroup.dagLock(True)
                mLocAim.dagLock(True)
                mLocBase.dagLock(True)
                
                mIKBallRotationControl.p_parent = mBallOrientGroup                    
                
                
                #Joint constraint -------------------------
                mIKBallRotationControl.masterGroup.p_parent = mPivotResultDriver
                mc.orientConstraint([mIKBallRotationControl.mNode],
                                    ml_ikJoints[self.int_handleEndIdx].mNode,
                                    maintainOffset = True)
                mc.parentConstraint([mPivotResultDriver.mNode],
                                    ml_ikJoints[self.int_handleEndIdx+1].mNode,
                                    maintainOffset = True)
                
                ATTR.set_default(mIKControl.mNode, 'extendIK', 1.0)
                mIKControl.extendIK = 0.0
                
                
            elif str_ikEnd in ['bank','pad'] or self.b_pivotSetup:
                mc.orientConstraint([mPivotResultDriver.mNode],
                                        ml_ikJoints[self.int_handleEndIdx].mNode,
                                        maintainOffset = True)

            else:
                mc.orientConstraint([mIKEndDriver.mNode],
                                    ml_ikJoints[self.int_handleEndIdx].mNode,
                                    maintainOffset = True)

            
            #Mid IK driver -----------------------------------------------------------------------
            log.debug("|{0}| >> mid IK driver.".format(_str_func))
            mMidControlDriver = mIKMid.doCreateAt()
            mMidControlDriver.addAttr('cgmName','{0}_midIK'.format(self.d_module['partName']))
            BLOCKUTILS.nameRoot_tagPartNode(self.mBlock, mMidControlDriver)
            mMidControlDriver.addAttr('cgmType','driver')
            mMidControlDriver.doName()
            mMidControlDriver.addAttr('cgmAlias', 'midDriver')
            
            if not ml_ikFullChain:
                if mIKControlBase:
                    l_midDrivers = [mIKControlBase.mNode]
                else:
                    l_midDrivers = [mRoot.mNode]
                    
                if str_ikEnd in ['tipCombo'] and mIKControlEnd:
                    log.debug("|{0}| >> mIKControlEnd + tipCombo...".format(_str_func))
                    l_midDrivers.append(mIKControl.mNode)
                else:
                    l_midDrivers.append(mIKHandleDriver.mNode)
    
                mc.pointConstraint(l_midDrivers, mMidControlDriver.mNode)
                
            mMidControlDriver.parent = mSpinGroupAdd#mIKGroup
            mIKMid.masterGroup.parent = mMidControlDriver
            mMidControlDriver.dagLock(True)
            
            #Mid IK trace
            log.debug("|{0}| >> midIK track Crv".format(_str_func, mIKMid))
            trackcrv,clusters = CORERIG.create_at([mIKMid.mNode,
                                                   ml_ikJoints[1].mNode],#ml_handleJoints[1]],
                                                  'linearTrack',
                                                  baseName = '{0}_midTrack'.format(self.d_module['partName']))
        
            mTrackCrv = cgmMeta.asMeta(trackcrv)
            mTrackCrv.p_parent = self.mModule
            mHandleFactory = mBlock.asHandleFactory()
            mHandleFactory.color(mTrackCrv.mNode, controlType = 'sub')
        
            for s in mTrackCrv.getShapes(asMeta=True):
                s.overrideEnabled = 1
                s.overrideDisplayType = 2
            
            #Need this to ikGroup and this overload
            #mTrackCrv.doConnectIn('visibility',"{0}".format(self.mPlug_visModule.p_combinedShortName))
            #mTrackCrv.doConnectIn('visibility',"{0}.v".format(mIKGroup.mNode))
            #Make md network to hide our track crvs...
            visArg = [{'result':[mTrackCrv.mNode, 'visibility'],
                       'drivers':[[mIKGroup.mNode,'v'],[self.mPlug_visModule.obj.mNode, self.mPlug_visModule.attr]]}]
            NODEFACTORY.build_mdNetwork(visArg)                
            
            #Full IK chain -----------------------------------------------------------------------
            if ml_ikFullChain:
                log.debug("|{0}| >> Full IK Chain...".format(_str_func))
                
                _d_ik= {'globalScaleAttr':mPlug_masterScale.p_combinedName,#mPlug_globalScale.p_combinedName,
                        'stretch':'translate',
                        'lockMid':False,
                        'rpHandle':mIKMid.mNode,
                        'baseName':'{0}_ikFullChain'.format(self.d_module['partName']),
                        'nameSuffix':'ikFull',
                        'controlObject':mIKControl.mNode,
                        'moduleInstance':self.mModule.mNode}
                
                if self.str_ikExtendSetup == 'rpFull':
                    _d_ik['solverType'] = 'ikRPsolver'
                else:
                    _d_ik['solverType'] = 'ikSpringSolver'                
                
                
                d_ikReturn = IK.handle(ml_ikFullChain[0],ml_ikFullChain[-1],**_d_ik)
                mIKHandle = d_ikReturn['mHandle']
                ml_distHandlesNF = d_ikReturn['ml_distHandles']
                mRPHandleNF = d_ikReturn['mRPHandle']
                
                mIKHandle.parent = mIKHandleDriver.mNode#handle to control	
                for mObj in ml_distHandlesNF[:-1]:
                    mObj.parent = mRoot
                ml_distHandlesNF[-1].parent = mIKControl.mNode#handle to control
                
                if self.str_ikLeverEndLock == 'outNeg':
                    #Our fix to keep the end from bending backwards. may need to put this behind an if
                    mc.transformLimits(ml_ikFullChain[-2].mNode,edit=True, rx=(0,360), erx= (1,0))
                
                #ml_distHandlesNF[1].parent = mIKMid
                #ml_distHandlesNF[1].t = 0,0,0
                #ml_distHandlesNF[1].r = 0,0,0
                
                #>>> Fix our ik_handle twist at the end of all of the parenting
                IK.handle_fixTwist(mIKHandle,_jointOrientation[0])#Fix the twist
                
                if _d_ik['solverType'] == 'ikSpringSolver':
                    ml_ikFullChain[0].p_parent = RIGFRAME.get_moduleScaleNoTransformGroup(self,mRoot)
                else:
                    ml_ikFullChain[0].p_parent = mRoot
                    
                if mIKControlBase:
                    mc.pointConstraint(mIKControlBase.mNode,ml_ikFullChain[0].mNode,maintainOffset=False)
                        

                    
                
        elif _ikSetup == 'spline':
            log.debug("|{0}| >> spline setup...".format(_str_func))
            ml_ribbonIkHandles = mRigNull.msgList_get('ribbonIKDrivers')
            if not ml_ribbonIkHandles:
                raise ValueError("No ribbon IKDriversFound")
        
            log.debug("|{0}| >> ribbon ik handles...".format(_str_func))
            
            if mIKControlBase:
                ml_ribbonIkHandles[0].parent = mIKControlBase
            else:
                ml_ribbonIkHandles[0].parent = mSpinGroup
                
            ml_ribbonIkHandles[-1].parent = mIKControl
        
            mc.aimConstraint(mIKControl.mNode,
                             ml_ribbonIkHandles[0].mNode,
                             maintainOffset = True, weight = 1,
                             aimVector = self.d_orientation['vectorAim'],
                             upVector = self.d_orientation['vectorUp'],
                             worldUpVector = self.d_orientation['vectorOut'],
                             worldUpObject = mSpinGroup.mNode,
                             worldUpType = 'objectRotation' )
        
            
            res_spline = IK.spline([mObj.mNode for mObj in ml_ikJoints],
                                   orientation = _jointOrientation,
                                   moduleInstance = self.mModule)
            mSplineCurve = res_spline['mSplineCurve']
            log.debug("|{0}| >> spline curve...".format(_str_func))
            

            #...ribbon skinCluster ---------------------------------------------------------------------
            log.debug("|{0}| >> ribbon skinCluster...".format(_str_func))                
            mSkinCluster = cgmMeta.validateObjArg(mc.skinCluster ([mHandle.mNode for mHandle in ml_ribbonIkHandles],
                                                                  mSplineCurve.mNode,
                                                                  tsb=True,
                                                                  maximumInfluences = 2,
                                                                  normalizeWeights = 1,dropoffRate=2.5),
                                                  'cgmNode',
                                                  setClass=True)
        
            mSkinCluster.doStore('cgmName', mSplineCurve)
            mSkinCluster.doName()    
            cgmGEN.func_snapShot(vars())
            
        elif _ikSetup == 'ribbon':
            log.debug("|{0}| >> ribbon setup...".format(_str_func))
            ml_ribbonIkHandles = mRigNull.msgList_get('ribbonIKDrivers')
            if not ml_ribbonIkHandles:
                raise ValueError("No ribbon IKDriversFound")
            
            
            
            log.debug("|{0}| >> ribbon ik handles...".format(_str_func))
            if mIKControlBase:
                ml_ribbonIkHandles[0].parent = mIKControlBase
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
            
            #reload(IK)
            mSurf = IK.ribbon([mObj.mNode for mObj in ml_ikJoints],
                              baseName = self.d_module['partName'] + '_ikRibbon',
                              driverSetup='stable',
                              connectBy='constraint',
                              paramaterization = mBlock.getEnumValueString('ribbonParam'),
                              moduleInstance = self.mModule)
            
            log.debug("|{0}| >> ribbon surface...".format(_str_func))
            """
            #Setup the aim along the chain -----------------------------------------------------------------------------
            for i,mJnt in enumerate(ml_ikJoints):
                mAimGroup = mJnt.doGroup(True,asMeta=True,typeModifier = 'aim')
                v_aim = [0,0,1]
                if mJnt == ml_ikJoints[-1]:
                    s_aim = ml_ikJoints[-2].masterGroup.mNode
                    v_aim = [0,0,-1]
                else:
                    s_aim = ml_ikJoints[i+1].masterGroup.mNode
        
                mc.aimConstraint(s_aim, mAimGroup.mNode, maintainOffset = True, #skip = 'z',
                                 aimVector = v_aim, upVector = [1,0,0], worldUpObject = mJnt.masterGroup.mNode,
                                 worldUpType = 'objectrotation', worldUpVector = [1,0,0])    
            """
            #...ribbon skinCluster ---------------------------------------------------------------------
            log.debug("|{0}| >> ribbon skinCluster...".format(_str_func))
            ml_skinDrivers = ml_ribbonIkHandles
            max_influences = 2
            if str_ikBase == 'hips':
                ml_skinDrivers.append(mHipHandle)
                max_influences = 3
            mSkinCluster = cgmMeta.validateObjArg(mc.skinCluster ([mHandle.mNode for mHandle in ml_skinDrivers],
                                                                  mSurf.mNode,
                                                                  tsb=True,
                                                                  maximumInfluences = max_influences,
                                                                  normalizeWeights = 1,dropoffRate=10),
                                                  'cgmNode',
                                                  setClass=True)
        
            mSkinCluster.doStore('cgmName', mSurf)
            mSkinCluster.doName()    
            cgmGEN.func_snapShot(vars())
            
            
            
        else:
            raise ValueError("Not implemented {0} ik setup".format(_ikSetup))
        
        
        
        #Parent --------------------------------------------------
        #Fk...
        #if str_ikBase == 'hips':
        #    mPlug_FKon.doConnectOut("{0}.visibility".format(ml_fkJoints[1].masterGroup.mNode))
        #    ml_fkJoints[0].p_parent = mIKControlBase
        #else:
        mPlug_FKon.doConnectOut("{0}.visibility".format(ml_fkJoints[0].masterGroup.mNode))            
        ml_blendJoints[0].parent = mRoot

        
        #ml_ikJoints[0].parent = mIKGroup            
        if mIKControlBase:
            #ml_ikJoints[0].p_parent = mIKControlBase
            mc.pointConstraint(mIKControlBase.mNode,ml_ikJoints[0].mNode,maintainOffset=False)
        
    if self.str_segmentType == 'bezier' and self.md_roll:
        mSettings = mRigNull.getMessageAsMeta('settings')
        if mSettings and mc.attributeQuery('result_IKon', node=mSettings.mNode, exists=True):
            mPlug_IKon = cgmMeta.cgmAttr(mSettings.mNode, 'result_IKon')
            for i in sorted(self.md_roll.keys()):
                if i == -1:
                    continue
                ml_tracks = (
                    (getattr(self, 'md_bezierIKTrackCurvesBySection', None) or {}).get(i))
                if not ml_tracks:
                    ml_tracks = mRigNull.msgList_get(
                        'bezierIKTrackCurves_{0}'.format(i)) or []
                if ml_tracks:
                    BEZIERIKBLOCK.rig_frame_bezier_ik_track_vis(
                        mRigNull, mPlug_IKon, ml_track_curves=ml_tracks)

    #cgmGEN.func_snapShot(vars())
    return    
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

def rig_frameSingle(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_frameSingle'.format(_short)
        log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
        log.debug(self)
        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        mRootParent = self.mConstrainNull
        
        ml_rigJoints = mRigNull.msgList_get('rigJoints')
        ml_fkJoints = mRigNull.msgList_get('fkJoints')
        ml_handleJoints = mRigNull.msgList_get('handleJoints')
        ml_baseIKDrivers = mRigNull.msgList_get('baseIKDrivers')
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        ml_formHandles = mBlock.msgList_get('formHandles')
        mPlug_globalScale = self.d_module['mPlug_globalScale']
        mRoot = mRigNull.rigRoot
        ml_ikFullChain = mRigNull.msgList_get('ikFullChainJoints')
        
        b_cog = False
        if mBlock.getMessage('cogHelper'):
            b_cog = True
            
        str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
        str_rigSetup = mBlock.getEnumValueString('rigSetup')

        #Changing targets - these change based on how the setup rolls through
        #mIKHandleDriver = mIKControl#...this will change with pivot
        if mBlock.ikSetup:
            mIKControl = mRigNull.controlIK                
            mIKHandleDriver = mIKControl
            mIKControlEnd = mRigNull.getMessageAsMeta('controlIKEnd')
            
            if mIKControlEnd:
                log.debug("|{0}| >> mIKControlEnd ...".format(_str_func))
                mIKHandleDriver = mIKControlEnd
            
        #Pivot Driver =======================================================================================
        mPivotHolderHandle = ml_formHandles[-1]
        if mPivotHolderHandle.getMessage('pivotHelper'):
            log.debug("|{0}| >> Pivot setup initial".format(_str_func))
            
            if str_ikEnd == 'ball':
                mPivotResultDriver = mBlock.pivotHelper.pivotBall.doCreateAt()
            else:
                if str_rigSetup == 'digit':
                    mPivotDriverHandle = ml_formHandles[-2]
                else:
                    mPivotDriverHandle = mPivotHolderHandle
                mPivotResultDriver = mPivotDriverHandle.doCreateAt()
            _part = self.d_module['partName']
            mPivotResultDriver.addAttr('cgmName','{0}_pivotResult'.format(_part))
            mPivotResultDriver.addAttr('cgmType','driver')
            mPivotResultDriver.doName()
            
            mPivotResultDriver.addAttr('cgmAlias', '{0}_PivotResult'.format(_part))
            mIKHandleDriver = mPivotResultDriver
            
            if mIKControlEnd:
                mIKControlEnd.masterGroup.p_parent = mPivotResultDriver
            
            mRigNull.connectChildNode(mPivotResultDriver,'pivotResultDriver','rigNull')#Connect
        
            
        #Lever ===========================================================================================
        if self.b_lever:
            log.debug("|{0}| >> Lever setup | main".format(_str_func))            
            #mLeverRigJnt = mRigNull.getMessage('leverRig',asMeta=True)[0]
            mLeverFK = mRigNull.leverFK
            mLeverFK.masterGroup.p_parent = mRoot#mRootParent
            #mLeverDirect = mRigNull.leverDirect
            """
            log.debug("|{0}| >> Lever rig aim".format(_str_func))

            mAimGroup = mLeverDirect.doGroup(True,asMeta=True,typeModifier = 'aim')
            mc.aimConstraint(ml_handleJoints[0].mNode,
                             mAimGroup.mNode,
                             maintainOffset = True, weight = 1,
                             aimVector = self.d_orientation['vectorAim'],
                             upVector = self.d_orientation['vectorUp'],
                             worldUpVector = self.d_orientation['vectorOut'],
                             worldUpObject = mLeverFK.mNode,
                             worldUpType = 'objectRotation' )"""
        
        
            log.debug("|{0}| >> Lever setup | LimbRoot".format(_str_func))            
            if not mRigNull.getMessage('limbRoot'):
                raise ValueError("No limbRoot found")
        
            mLimbRoot = mRigNull.limbRoot
            log.debug("|{0}| >> Found limbRoot : {1}".format(_str_func, mLimbRoot))
            mRoot = mLimbRoot
                        
        
        #>> Build IK ======================================================================================
        if mBlock.ikSetup:
            _ikSetup = mBlock.getEnumValueString('ikSetup')
            log.debug("|{0}| >> IK Type: {1}".format(_str_func,_ikSetup))    
        
            if not mRigNull.getMessage('rigRoot'):
                raise ValueError("No rigRoot found")
            if not mRigNull.getMessage('controlIK'):
                raise ValueError("No controlIK found")            
            
            mIKControl = mRigNull.controlIK
            mSettings = mRigNull.settings
            ml_ikJoints = mRigNull.msgList_get('ikJoints')
            mPlug_FKIK = cgmMeta.cgmAttr(mSettings.mNode,'FKIK',attrType='float',lock=False,keyable=True)
            _jointOrientation = self.d_orientation['str']
            
            mStart = ml_ikJoints[0]
            mEnd = ml_ikJoints[self.int_handleEndIdx]
            _start = ml_ikJoints[0].mNode
            _end = ml_ikJoints[self.int_handleEndIdx].mNode
            
            
            #>>> Setup a vis blend result
            mPlug_FKon = cgmMeta.cgmAttr(mSettings,'result_FKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
            mPlug_IKon = cgmMeta.cgmAttr(mSettings,'result_IKon',attrType='float',defaultValue = 0,keyable = False,lock=True,hidden=True)	
        
            NODEFACTORY.createSingleBlendNetwork(mPlug_FKIK.p_combinedName,
                                                 mPlug_IKon.p_combinedName,
                                                 mPlug_FKon.p_combinedName)
            
            #IK...
            mIKGroup = mRoot.doCreateAt()
            mIKGroup.doStore('cgmTypeModifier','ik')
            mIKGroup.doName()
            
            mRigNull.connectChildNode(mIKGroup,'ikGroup','rigNull')#Connect
        
                        
            
            mPlug_IKon.doConnectOut("{0}.visibility".format(mIKGroup.mNode))
            
            mIKGroup.parent = mRoot
            mIKControl.masterGroup.parent = mIKGroup
            
            mIKControlBase = mRigNull.getMessageAsMeta('controlIKBase')
            
            if mIKControlBase:
                log.debug("|{0}| >> Found controlBaseIK : {1}".format(_str_func, mIKControlBase))            
                mIKControlBase.masterGroup.p_parent = mIKGroup
                
            
            if mIKControlEnd:
                mIKControlEnd.masterGroup.p_parent = mIKGroup
                
           
            if _ikSetup == 'rp':
                log.debug("|{0}| >> rp setup...".format(_str_func,_ikSetup))
                
                """
                #Make a spin group
                log.debug("|{0}| >> spin Group...".format(_str_func,_ikSetup))                
                mSpinGroup = mStart.doGroup(False,False,asMeta=True)
                mSpinGroup.doCopyNameTagsFromObject(self.mModule.mNode, ignore = ['cgmName','cgmType'])	
                mSpinGroup.addAttr('cgmName','{0}NoFlipSpin'.format(self.d_module['partName']))
                mSpinGroup.doName()
                ATTR.set(mSpinGroup.mNode, 'rotateOrder', _jointOrientation)
            
                mSpinGroup.parent = mIKGroup
                mSpinGroup.doGroup(True,True,typeModifier='zero')
                mSpinGroupAdd = mSpinGroup.doDuplicate()
            
                mSpinGroupAdd.doStore('cgmTypeModifier','addSpin')
                mSpinGroupAdd.doName()
                mSpinGroupAdd.p_parent = mSpinGroup

            
                mSpinTarget = mIKControl
            
                if mBlock.ikRPAim:
                    mc.aimConstraint(mSpinTarget.mNode, mSpinGroup.mNode, maintainOffset = False,
                                     aimVector = [0,0,1], upVector = [0,1,0], 
                                     worldUpType = 'none')
                else:
                    mc.aimConstraint(mSpinTarget.mNode, mSpinGroup.mNode, maintainOffset = False,
                                     aimVector = [0,0,1], upVector = [0,1,0], 
                                     worldUpObject = mSpinTarget.mNode,
                                     worldUpType = 'objectrotation', 
                                     worldUpVector = self.v_twistUp)
            
                mPlug_spinMid = cgmMeta.cgmAttr(mSpinTarget,'spinMid',attrType='float',defaultValue = 0,keyable = True,lock=False,hidden=False)	
            
                if self.d_module['mirrorDirection'].lower() == 'right':
                    str_arg = "{0}.r{1} = -{2}".format(mSpinGroupAdd.mNode,
                                                       _jointOrientation[0].lower(),
                                                       mPlug_spinMid.p_combinedShortName)
                    log.debug("|{0}| >> Right knee spin: {1}".format(_str_func,str_arg))        
                    NODEFACTORY.argsToNodes(str_arg).doBuild()
                else:
                    mPlug_spinMid.doConnectOut("{0}.r{1}".format(mSpinGroupAdd.mNode,_jointOrientation[0]))
            
                mSpinGroup.dagLock(True)
                mSpinGroupAdd.dagLock(True)
                """
                
                mc.aimConstraint(mIKControl.mNode, ml_ikJoints[0].mNode, maintainOffset = True,
                                 aimVector = [0,0,1], upVector = [0,1,0], 
                                 worldUpObject = mIKControl.mNode,
                                 worldUpType = 'objectrotation', 
                                 worldUpVector = [0,1,0])                
                
                
                #mIKMid = mRigNull.controlIKMid
                
                #res_ikScale = self.UTILS.get_blockScale(self,
                #                                        '{0}_ikMeasure'.format(self.d_module['partName'],),
                 #                                       self.ml_handleTargetsCulled)
                #mPlug_masterScale = res_ikScale[0]
                #mMasterCurve = res_ikScale[1]
                #mMasterCurve.p_parent = mRoot
                #self.fnc_connect_toRigGutsVis( mMasterCurve )
                #mMasterCurve.dagLock(True)
                
                #Unparent the children from the end while we set stuff up...
                ml_end_children = mEnd.getChildren(asMeta=True)
                if ml_end_children:
                    for mChild in ml_end_children:
                        mChild.parent = False
                        
                
                #Build the IK ---------------------------------------------------------------------
                #if mIKControlEnd and str_ikEnd in ['tipCombo']:
                #    mMainIKControl = mIKControlEnd
                #else:
                mMainIKControl = mIKControl
                


                
                if mIKControlEnd:
                    mIKEndDriver = mIKControlEnd
                else:
                    mIKEndDriver = mIKControl
                    
                mc.orientConstraint([mIKEndDriver.mNode],
                                    #ml_ikJoints[self.int_handleEndIdx].mNode,
                                    ml_ikJoints[-1].mNode,                                    
                                    maintainOffset = True)
                mc.pointConstraint([mIKEndDriver.mNode],
                                    #ml_ikJoints[self.int_handleEndIdx].mNode,
                                    ml_ikJoints[-1].mNode,                                    
                                    maintainOffset = True)                
                if ml_end_children:
                    for mChild in ml_end_children:
                        mChild.parent = mEnd                
                
                #mc.scaleConstraint([mIKControl.mNode],
                #                    ml_ikJoints[self.int_handleEndIdx].mNode,
                #                    maintainOffset = True)                
                #if mIKControlBase:
                    #ml_ikJoints[0].parent = mRigNull.controlIKBase
                
                #if mIKControlBase:
                    #mc.pointConstraint(mIKControlBase.mNode, ml_ikJoints[0].mNode,maintainOffset=True)

        
            else:
                raise ValueError("Not implemented {0} ik setup".format(_ikSetup))
            
            
            
            #Parent --------------------------------------------------
            #Fk...
            #if str_ikBase == 'hips':
            #    mPlug_FKon.doConnectOut("{0}.visibility".format(ml_fkJoints[1].masterGroup.mNode))
            #    ml_fkJoints[0].p_parent = mIKControlBase
            #else:
            mPlug_FKon.doConnectOut("{0}.visibility".format(ml_fkJoints[0].masterGroup.mNode))            
            ml_blendJoints[0].parent = mRoot
            if ml_ikFullChain:
                ml_ikFullChain[0].p_parent = mRoot
            
            if mBlock.ikSetup:
                ml_ikJoints[0].parent = mIKGroup            
                if mIKControlBase:
                    mc.pointConstraint(mIKControlBase.mNode,ml_ikJoints[0].mNode,maintainOffset=False)
            
        #cgmGEN.func_snapShot(vars())
        return    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        



@cgmGEN.Timer
def rig_blendFrame(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_blendFrame'
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mRootParent = self.mConstrainNull
    
    ml_rigJoints = mRigNull.msgList_get('rigJoints')
    ml_fkJoints = mRigNull.msgList_get('fkJoints')
    #ml_fkAttachJoints = mRigNull.msgList_get('fkAttachJoints')
    ml_fkAttachJoints = []
    for mObj in ml_fkJoints:
        mAttach = mObj.getMessageAsMeta('fkAttach')
        ml_fkAttachJoints.append(mAttach or mObj)
        
    _str_ikOrientEndTo = mBlock.getEnumValueString('ikOrientEndTo')
        
    ml_ikJoints = mRigNull.msgList_get('ikJoints')
    if not ml_ikJoints:
        log.debug("|{0}| >> No ik setup...".format(_str_func))        
        return True 
    ml_blendJoints = mRigNull.msgList_get('blendJoints')
    
    mSettings = mRigNull.settings    
    mPlug_FKIK = cgmMeta.cgmAttr(mSettings,'FKIK',attrType='float',lock=False,keyable=True)
    
    ml_scaleJoints = []
    def getScaleJoint(mJnt):
        mDup = mJnt.doDuplicate(po=True,ic=False)
        mDup.p_parent = mJnt
        mDup.rename("{0}_scaled".format(mJnt.p_nameBase))
        mDup.connectParentNode(mJnt,'source','scaleJoint')
        mDup.resetAttrs()
        ml_scaleJoints.append(mDup)
        return mDup
    
    
    if mBlock.getEnumValueString('rigSetup') == 'digit' and self.str_root_dynParentScaleMode != ['space']:
        #This was causing issues with toe setup , need to resolve...
        log.debug("|{0}| >> Digit mode. Scale constraining deform null...".format(_str_func))
        #raise ValueError,"This was causing issues with toe setup , need to resolve..."
        self.mDeformNull.p_parent = self.md_dynTargetsParent['attachDriver'].mNode
    
    #Setup blend ----------------------------------------------------------------------------------
    if self.b_scaleSetup:
        log.debug("|{0}| >> scale blend chain setup...".format(_str_func))
        
        log.debug("|{0}| >> fk setup...".format(_str_func))
        
        str_aimAxis = self.d_orientation['str'][0]
        """
        #Scale setup for fk joints -------------------------------------------------------------------
        for i,mJnt in enumerate(ml_fkJoints[1:self.int_handleEndIdx+1]):
            mDup = mJnt.doDuplicate(po=True,ic=False)
            mDup.p_parent = ml_fkJoints[i]
            mDup.rename("{0}_scaleHolder".format(mJnt.p_nameBase))
            print mDup
            
            mJnt.masterGroup.p_parent = mDup
            
            mPlug_base = cgmMeta.cgmAttr(mDup.mNode,
                                         "aimBase",
                                         attrType = 'float',
                                         lock=True,
                                         value=ATTR.get(mDup.mNode,"t{0}".format(str_aimAxis)))
            mPlug_inverse = cgmMeta.cgmAttr(mDup.mNode,
                                            "aimInverse",
                                            attrType = 'float',
                                            lock=True)
            
            
            l_argBuild = []
            l_argBuild.append("{0} = 1 / {1}".format(mPlug_inverse.p_combinedShortName,
                                                     "{0}.s{1}".format(ml_fkJoints[i].mNode, str_aimAxis)))
            l_argBuild.append("{0} = {1} * {2}".format("{0}.t{1}".format(mDup.mNode, str_aimAxis),
                                                       mPlug_inverse.p_combinedShortName,
                                                       mPlug_base.p_combinedShortName))
            for arg in l_argBuild:
                log.debug("|{0}| >> Building arg: {1}".format(_str_func,arg))
                NODEFACTORY.argsToNodes(arg).doBuild()
        """
        

        #pprint.pprint(vars())
        

        log.debug(cgmGEN._str_subLine)    

        log.debug("|{0}| >> ik setup...".format(_str_func))
        
        #Scale setup for ik joints -------------------------------------------------------------------
        ml_ikScaleTargets = []
        ml_ikScaleDrivers = copy.copy(ml_ikJoints)
        
        for i,mJnt in enumerate(ml_ikScaleDrivers[:self.int_handleEndIdx]):
            ml_ikScaleDrivers[i] = getScaleJoint(mJnt)
            
        ml_blendScaleTargets = []
        for i,mJnt in enumerate(ml_blendJoints):
            if mJnt in ml_blendJoints[:self.int_handleEndIdx]:
                ml_blendScaleTargets.append(getScaleJoint(mJnt))
            else:
                ml_blendScaleTargets.append(mJnt)
        
        mIKControl = mRigNull.getMessageAsMeta('controlIK')
        mIKControlBase = mRigNull.getMessageAsMeta('controlIKBase')
        mLimbRoot = mRigNull.getMessageAsMeta('limbRoot')
        mIKControlMid = mRigNull.getMessageAsMeta('controlIKMid')

        if mIKControlBase:
            log.debug("|{0}| >> Found controlBaseIK : {1}".format(_str_func, mIKControlBase))        
            ml_ikScaleTargets.append(mIKControlBase)
        elif mLimbRoot:
            ml_ikScaleTargets.append(mLimbRoot)
        else:
            ml_ikScaleTargets.append(mRoot)
        
        ml_ikScaleTargets.append(ml_ikJoints[self.int_handleEndIdx])#mIKControl
        log.debug("|{0}| >> Constrain ik 0 to : {1}".format(_str_func, ml_ikScaleTargets[0]))
        mc.scaleConstraint(ml_ikScaleTargets[0].mNode, ml_ikScaleDrivers[0].mNode,
                           maintainOffset=True,
                           scaleCompensate=False)
        
        log.debug("|{0}| >> Constrain ik end to : {1}".format(_str_func,mIKControl))
        mc.scaleConstraint(mIKControl.mNode, ml_ikScaleDrivers[self.int_handleEndIdx].mNode,
                           maintainOffset=True,
                           scaleCompensate=False)
        
        _targets = [mHandle.mNode for mHandle in ml_ikScaleTargets]
    
        #Scale setup for mid set IK
        """
        if mIKControlMid:
            log.debug("|{0}| >> Mid control scale...".format(_str_func))                    
            mMasterGroup = mIKControlMid.masterGroup
            _vList = DIST.get_normalizedWeightsByDistance(mMasterGroup.mNode,_targets)
            _scale = mc.scaleConstraint(_targets,mMasterGroup.mNode,maintainOffset = True)#Point contraint loc to the object
            CONSTRAINT.set_weightsByDistance(_scale[0],_vList)                
            ml_ikScaleTargets.append(mIKControlMid)
            _targets = [mHandle.mNode for mHandle in ml_ikScaleTargets]"""
    
        for mJnt in ml_ikScaleDrivers[1:self.int_handleEndIdx]:
            _vList = DIST.get_normalizedWeightsByDistance(mJnt.mNode,_targets)
            _scale = mc.scaleConstraint(_targets,mJnt.mNode,maintainOffset = True,
                                        #skip = str_aimAxis,
                                        scaleCompensate=False)#Point contraint loc to the object
            CONSTRAINT.set_weightsByDistance(_scale[0],_vList)
    
        #for mJnt in ml_ikJoints[1:]:
            #mJnt.p_parent = mIKGroup
            
        for mJnt in ml_ikJoints[self.int_handleEndIdx:]:
            mJnt.segmentScaleCompensate = False
            
        for mJnt in ml_blendJoints:
            mJnt.segmentScaleCompensate = False
            if mJnt == ml_blendJoints[0]:
                continue
            mJnt.p_parent = ml_blendJoints[0].p_parent
        log.debug(cgmGEN._str_subLine)    
        
        if _str_ikOrientEndTo == 'previous':
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikScaleDrivers,ml_blendJoints,
                                        driver = mPlug_FKIK.p_combinedName,
                                        l_constraints=['point'])
            
            ml_ikScaleDrivers[-1] = ml_ikScaleDrivers[-2]
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikScaleDrivers,ml_blendJoints,
                                        driver = mPlug_FKIK.p_combinedName,
                                        l_constraints=['orient'])                
        else:
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikScaleDrivers,ml_blendJoints,
                                        driver = mPlug_FKIK.p_combinedName,
                                        l_constraints=['parent'])
        
        RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikScaleDrivers,ml_blendScaleTargets,
                                    driver = mPlug_FKIK.p_combinedName,
                                    d_scale = {'scaleCompensate':False},
                                    l_constraints=['scale'])

        for mJnt in ml_scaleJoints:
            mJnt.dagLock(True)
            
        if self.str_segmentType == 'parent':
            for i,mJnt in enumerate(ml_blendJoints):
                mRigJoint = mJnt.getMessageAsMeta('rigJoint')
                mScaleJoint = mJnt.getMessageAsMeta('scaleJoint')
                if mScaleJoint and mRigJoint:
                    mRigJoint.masterGroup.p_parent = mScaleJoint

    else:
        log.debug("|{0}| >> Normal setup...".format(_str_func))
        
        if _str_ikOrientEndTo == 'previous':
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikJoints,ml_blendJoints,
                                        driver = mPlug_FKIK,
                                        l_constraints=['point'])
            
            ml_ikJoints[-1] = ml_ikJoints[-2]
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikJoints,ml_blendJoints,
                                        driver = mPlug_FKIK,
                                        l_constraints=['orient'])                
            
        else:
            RIGCONSTRAINT.blendChainsBy(ml_fkAttachJoints,ml_ikJoints,ml_blendJoints,
                                        driver = mPlug_FKIK,
                                        l_constraints=['parent'])
            
            
            
                       
        
@cgmGEN.Timer
def rig_pivotSetup(self):
    _short = self.d_block['shortName']
    _str_func = 'rig_pivotSetup'.format(_short)
    log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
    log.debug(self)
    
    if not self.b_pivotSetup and not self.b_followParentBank:
        log.debug("|{0}| >> No pivot setup...".format(_str_func))
        return True
    
    mBlock = self.mBlock
    mRigNull = self.mRigNull
    mRootParent = self.mConstrainNull
    mModule = self.mModule
    _jointOrientation = self.d_orientation['str']
    _side = mBlock.atUtils('get_side')
    mRoot = mRigNull.rigRoot
    
    #ml_rigJoints = mRigNull.msgList_get('rigJoints')
    #ml_fkJoints = mRigNull.msgList_get('fkJoints')
    #ml_handleJoints = mRigNull.msgList_get('handleJoints')
    #ml_baseIKDrivers = mRigNull.msgList_get('baseIKDrivers')
    #ml_blendJoints = mRigNull.msgList_get('blendJoints')
    #ml_formHandles = mBlock.msgList_get('formHandles')
    #mPlug_globalScale = self.d_module['mPlug_globalScale']
    #mRoot = mRigNull.rigRoot

    #str_ikBase = ATTR.get_enumValueString(mBlock.mNode,'ikBase')
    
    
    
    #Changing targets - these change based on how the setup rolls through
    #mIKHandleDriver = mIKControl#...this will change with pivot
    
    if mBlock.ikSetup:
        mIKControl = mRigNull.controlIK        
        mIKControlEnd = mRigNull.getMessageAsMeta('controlIKEnd')
        if mIKControlEnd:
            log.debug("|{0}| >> mIKControlEnd ...".format(_str_func))
            mIKHandleDriver = mIKControlEnd
        else:
            mIKHandleDriver = mIKControl
        
    #Follow parent bank ===============================================================================
    if self.b_followParentBank:
        log.debug("|{0}| >> followParentBank setup ...".format(_str_func)+'-'*40)
        ml_followParentBankJoints = mRigNull.msgList_get('followParentBankJoints')
        mControlFollowParentBank = mRigNull.getMessageAsMeta('controlFollowParentBank')
    
        #ml_followParentBankJoints[0].p_parent = self.mPivotResult_moduleParent
        mLimbRoot = mRigNull.getMessageAsMeta('limbRoot')
        if not mLimbRoot:
            mLimbRoot = mRoot
        ml_followParentBankJoints[0].p_parent = mLimbRoot
        #mc.parentConstraint(mLimbRoot.mNode,
        #                    ml_followParentBankJoints[0].mNode,
        #                    maintainOffset = True)
    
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
    
        if 'yes' == 'yes':
            ml_chain1 = ml_followParentBankJoints[:-1]
            mChain2Base = ml_followParentBankJoints[-2].doDuplicate(po=True)
            mChain2Base.p_parent = ml_followParentBankJoints[-2]
    
            ml_followParentBankJoints[-1].p_parent = mChain2Base
            ml_chain2 = [mChain2Base, ml_followParentBankJoints[-1]]
            #pprint.pprint(vars())
    
            #Make our fk chain -----------------------------------------------------
            mFKAim_base = ml_followParentBankJoints[0].doDuplicate(po=True)
            mFKAim_end = ml_followParentBankJoints[-1].doDuplicate(po=True)
            ml_fkAimJoints = [mFKAim_base, mFKAim_end]
            mFKAim_end.p_parent = mFKAim_base
    
            mFKAim_base.p_parent = mLimbRoot
    
            JOINT.orientChain(ml_fkAimJoints,
                              worldUpAxis=self.mVec_up)
    
            for i,mJnt in enumerate(ml_fkAimJoints):
                mJnt.rename('{0}_bank_fkDriver_{1}'.format(self.d_module['partName'],i))
    
    
    
            #IK follow setup -------------------------------------------------------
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
    
            #--------------------------------------------------------------
    
    
        else:
            #Build IK Chain
            log.debug("|{0}| >> followParentBank ik chain ...".format(_str_func)+'-'*40)
    
            d_return = IK.handle(ml_followParentBankJoints[0].mNode,
                                 ml_followParentBankJoints[-1].mNode,
                                 solverType='ikSCsolver',
                                 baseName=self.d_module['partName'] + 'followParentBankIK',
                                 moduleInstance=mModule)
    
            mIKHandle = d_return['mHandle']
            mIKHandle.parent = mControlFollowParentBank
    
        #Connect the parts -------------------------------------------------------------------------
        log.debug("|{0}| >> pivotBank | ik connection setup ...".format(_str_func)+'-'*40)
        
        def create_digitParentBlendDag(mBankDriver,
                                       plugToRigNull,
                                       alias,
                                       mRoot,
                                       mParentSettings,
                                       attrOne,
                                       attrTwo):
        
            #Need to create a dag to blend
            #Create a dag as a solid base
            #Find parent blend attrs            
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
            
            #Connect                                  
            _parentsettings = mParentSettings.mNode
            ATTR.connect("{0}.{1}".format(_parentsettings,attrOne),
                         "{0}.{1}".format(_constraint,targetWeights[0]))
            ATTR.connect("{0}.{1}".format(_parentsettings,attrTwo),
                         "{0}.{1}".format(_constraint,targetWeights[1]))    
                
            
            
            mBlend.doStore('cgmAlias', alias)                    
            mRigNull.connectChildNode(mBlend,plugToRigNull,'rigNull')#Connect        
            
            return mBlend
        
        mParentSettings = self.d_module['mModuleParent'].rigNull.settings
        
        if mParentSettings.hasAttr('result_IKon'):
            create_digitParentBlendDag(mIKControlTarget,'bankParentIKDriver',
                                       'followParentBank',mLimbRoot,mParentSettings,
                                       'result_FKon','result_IKon')
        
        #mIKControlTarget.doStore('cgmAlias', 'followParentBank')        
        #mRigNull.connectChildNode(mIKControlTarget,'bankParentIKDriver','rigNull')#Connect        
        
        if mParentSettings.hasAttr('result_FKon'):
        
            log.debug("|{0}| >> pivotBank | fk connection setup ...".format(_str_func)+'-'*40)
            #mRigNull.connectChildNode(ml_fkAimJoints[0].mNode,'bankParentFKDriver','rigNull')#Connect
            create_digitParentBlendDag(ml_fkAimJoints[0],'bankParentFKDriver',
                                       'followParentBank',mLimbRoot,mParentSettings,
                                       'result_FKon','result_IKon')
    
        #Setup blends to turn off and on
        mFKGroup = self.mRigNull.getMessageAsMeta('fkGroup')

        
        mc.aimConstraint(mControlFollowParentBank.mNode, ml_fkAimJoints[0].mNode, maintainOffset = True,
                         aimVector = [0,0,1], upVector = [0,1,0], 
                         worldUpObject = mLimbRoot.mNode,
                         worldUpType = 'objectrotation', 
                         worldUpVector = [0,1,0])
        """
            mc.aimConstraint(ml_followParentBankJoints[-1].mNode, mAimGroup.mNode, maintainOffset = True,
                             aimVector = [0,0,1], upVector = [0,1,0], 
                             worldUpObject = mFKGroup.mNode,
                             worldUpType = 'objectrotation', 
                             worldUpVector = [0,1,0])"""
    
        #mc.parentConstraint(ml_followParentBankJoints[0].mNode, mLimbRoot.mNode, maintainOffset=True)
    

        """
            mc.parentConstraint(mIKControlTarget.mNode,
                                mIKControl.mNode,
                                maintainOffset=True)"""

        
    #Pivot Driver ===============================================================================
    mBallPivotJoint = None
    mBallWiggleJoint = None
    
    if self.b_pivotSetup:
        mPivotResultDriver = mRigNull.getMessage('pivotResultDriver',asMeta=True)[0]
        _pivotSetup = ATTR.get_enumValueString(self.mBlock.mNode,'ikEnd')
        
        if self.b_leverEnd or _pivotSetup in ['pad']:
            _pivotSetup == 'bank'
            
        mToeIK = False
        mBallIK = False
        b_realToe = False
        
        if _pivotSetup == 'foot' and not self.str_ikRollSetup == 'control':
            log.debug("|{0}| >> foot ...".format(_str_func))
            
            _mode = 'foot'
            
            ml_ikJoints = mRigNull.msgList_get('ikJoints')
            if self.mToe:
                mToeIK = ml_ikJoints.pop(-1)
                b_realToe = True
            if self.mBall:
                mBallIK = ml_ikJoints.pop(-1)
                
                if not mToeIK:
                    mToeIK = mRigNull.getMessageAsMeta('toe_helpJoint')
                    
            
            mAnkleIK = ml_ikJoints[-1]
            mBallPivotJoint = mRigNull.getMessageAsMeta('pivot_ballJoint')
            mBallWiggleJoint = mRigNull.getMessageAsMeta('pivot_ballWiggle')
            for mObj in mBallPivotJoint,mBallWiggleJoint:
                if mObj:
                    mObj.radius = 0
            #pprint.pprint(vars())

        else:
            _mode = 'default'
            
        
        #pprint.pprint(vars())
        

        #Enhanced Pivot Setup ========================================================================================
        _pivot_kws = {}
        specialPivotSetup = "default"
        _ikEnd = mBlock.getEnumValueString('ikEnd')
        mPivotResultDriven = mPivotResultDriver

        if _ikEnd == 'wobble':
            _pivot_kws['l_pivotOrder'] = ['spin','tilt','center']
            specialPivotSetup = 'wobble'
            _pivot_kws['setupWobble'] = True
        elif _ikEnd == 'ball':
            _pivot_kws['l_pivotOrder'] = ['spin','tilt']
            specialPivotSetup = 'ballRotate'

            mPivotResultDriven = mPivotResultDriver.doGroup(True, True, asMeta=True)
            mPivotResultDriver.p_parent = False
            

            
        mBlock.atBlockUtils('pivots_setup',
                            mControl = mIKControl, 
                            mRigNull = mRigNull, 
                            pivotResult = mPivotResultDriven,
                            mBallJoint= mBallPivotJoint,
                            mBallWiggleJoint = mBallWiggleJoint,
                            mToeJoint = mToeIK,
                            rollSetup = _mode,
                            setup = specialPivotSetup,
                            #mDag = mIKHandleDriver,
                            front = 'front', back = 'back', **_pivot_kws)#front, back to clear the toe, heel defaults

        #Reparent the children
        if _ikEnd == 'ball':
            mPivotResultDriver.p_parent = mPivotResultDriven
        
        
        if self.str_ikRollSetup == 'control' and mBlock.addBall:
            log.debug(cgmGEN.logString_start(_str_func,'Control ball setup...'))
            
            mParentUse = mPivotResultDriver.p_parent
            mToeControl = False
            log.debug(cgmGEN.logString_sub(_str_func,'roll control setup'))
            ml_ikJoints = mRigNull.msgList_get('ikJoints')
            
            if self.mToe:
                mToeIK = ml_ikJoints.pop(-1)
                b_realToe = True
                mToeControl = mRigNull.controlIKToe
                #mToeControl.masterGroup.p_parent = mParentUse
                mc.parentConstraint(mToeControl.mNode, mToeIK.mNode,maintainOffset = False)
                
                if self.b_scaleSetup:
                    mc.scaleConstraint(mToeControl.mNode, mToeIK.mNode,maintainOffset = False)
                    
                
            if self.mBall:
                mBallIK = ml_ikJoints.pop(-1)
                if not mToeIK:
                    mToeIK = mRigNull.getMessageAsMeta('toe_helpJoint')
                mBallControl = mRigNull.controlIKBall
                mBallHingeControl = mRigNull.controlIKBallHinge
                mBallHingeControl.masterGroup.p_parent = mParentUse
                mBallControl.masterGroup.p_parent = mParentUse
                
                #mBallIK.p_parent = mParentUse                    
                mParentUse = mBallControl
                mc.parentConstraint(mBallControl.mNode, mBallIK.mNode,maintainOffset = False)
                mc.pointConstraint( mBallHingeControl.mNode,mBallControl.masterGroup.mNode,maintainOffset = False)
                
                if self.b_scaleSetup:
                    mc.scaleConstraint(mBallControl.mNode, mBallIK.mNode,maintainOffset = False)
                
                
                mPivotResultDriver.p_parent = mBallHingeControl
                if mToeControl:
                    mToeControl.masterGroup.p_parent = mBallControl
                    
            
            #if mBlock.addLeverEnd:
               #ml_ikJoints.pop(-1)
                
            mAnkleIK = ml_ikJoints[-1]
            
            """
            mc.aimConstraint([mBallControl.mNode], mAnkleIK.mNode,maintainOffset=True,
                             aimVector = self.d_orientation['vectorAim'],
                             upVector = self.d_orientation['vectorUp'],
                             worldUpVector = self.d_orientation['vectorOut'],
                             worldUpObject = mBallControl.mNode,
                             worldUpType = 'objectRotation')  """
            
            if not mBlock.addLeverEnd:
                mc.delete(mAnkleIK.getConstraintsTo())
                mc.orientConstraint([mBallHingeControl.mNode],mAnkleIK.mNode,maintainOffset=True)

                if self.b_scaleSetup:
                    mc.scaleConstraint(mBallHingeControl.mNode, mAnkleIK.mNode,maintainOffset = False)             
            
            """
            #Create foot IK -----------------------------------------------------------------------------
            d_ballReturn = IK.handle(mAnkleIK.mNode,mBallIK.mNode,solverType='ikSCsolver',
                                     baseName=mAnkleIK.cgmName,moduleInstance=mModule)
            mi_ballIKHandle = d_ballReturn['mHandle']
            mi_ballIKHandle.parent = mBallControl.mNode#ballIK to toe
            
            #Create toe IK -------------------------------------------------------------------------------
            d_toeReturn = IK.handle(mBallIK.mNode,mToeIK.mNode,solverType='ikSCsolver',
                                    baseName=mBallIK.cgmName,moduleInstance=mModule)
            mi_toeIKHandle = d_toeReturn['mHandle']
            mi_toeIKHandle.parent = mToeControl.mNode#toeIK to wiggle"""
            
                    
        elif _mode == 'foot':#and not mBlock.addLeverEnd and not self.b_quadFront:
            log.debug("|{0}| >> foot ik".format(_str_func))
            
            #Create foot IK -----------------------------------------------------------------------------
            d_ballReturn = IK.handle(mAnkleIK.mNode,mBallIK.mNode,solverType='ikSCsolver',
                                     baseName=mAnkleIK.cgmName,moduleInstance=mModule)
            mi_ballIKHandle = d_ballReturn['mHandle']
            mi_ballIKHandle.parent = mBallPivotJoint.mNode#ballIK to toe
            #mi_ballIKHandle.doSnapTo(self.mBall.mNode)
            
            #Create toe IK -------------------------------------------------------------------------------
            d_toeReturn = IK.handle(mBallIK.mNode,mToeIK.mNode,solverType='ikSCsolver',
                                    baseName=mBallIK.cgmName,moduleInstance=mModule)
            mi_toeIKHandle = d_toeReturn['mHandle']
            mi_toeIKHandle.parent = mBallWiggleJoint.mNode#toeIK to wiggle        
            #mi_toeIKHandle.doSnapTo(self.mToe.mNode)
    
            if mToeIK and b_realToe:
                mPlug_toeUpDn = cgmMeta.cgmAttr(mIKControl,'toeLift',attrType='float',defaultValue = 0,keyable = True)
                mPlug_toeTwist= cgmMeta.cgmAttr(mIKControl,'toeTwist',attrType='float',defaultValue = 0,keyable = True)                
                mPlug_toeWiggle= cgmMeta.cgmAttr(mIKControl,'toeSide',attrType='float',defaultValue = 0,keyable = True)                
                
                mPlug_toeUpDn.doConnectOut("%s.r%s"%(mToeIK.mNode,_jointOrientation[2].lower()))
                
                if _side in ['right']:
                    str_arg = "{0}.r{1} = -{2}".format(mToeIK.mNode,
                                                       _jointOrientation[0].lower(),
                                                       mPlug_toeTwist.p_combinedShortName)
                    log.debug("|{0}| >> Toe Right arg: {1}".format(_str_func,str_arg))        
                    NODEFACTORY.argsToNodes(str_arg).doBuild()
                    
                    str_arg = "{0}.r{1} = -{2}".format(mToeIK.mNode,
                                                       _jointOrientation[1].lower(),
                                                       mPlug_toeWiggle.p_combinedShortName)
                    log.debug("|{0}| >> Toe Right arg: {1}".format(_str_func,str_arg))        
                    NODEFACTORY.argsToNodes(str_arg).doBuild()                    
                else:
                    mPlug_toeTwist.doConnectOut("%s.r%s"%(mToeIK.mNode,_jointOrientation[0].lower()))
                    mPlug_toeWiggle.doConnectOut("%s.r%s"%(mToeIK.mNode,_jointOrientation[1].lower()))
    #except Exception,err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

            
#@cgmGEN.Timer
def rig_matchSetup(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_matchSetup'.format(_short)
        log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
  
        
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
    


@cgmGEN.Timer
def rig_cleanUp(self):
    try:
        _short = self.d_block['shortName']
        _str_func = 'rig_cleanUp'
        log.debug("|{0}| >> ...".format(_str_func)+cgmGEN._str_hardBreak)
        log.debug(self)
        
        mBlock = self.mBlock
        mRigNull = self.mRigNull
        mSettings = mRigNull.settings
        mRoot = mRigNull.rigRoot
        
        if not mRoot.hasAttr('cgmAlias'):
            mRoot.addAttr('cgmAlias','{0}_root'.format(self.d_module['partName']))
            
        #mRootParent = self.mConstrainNull
        mMasterControl= self.d_module['mMasterControl']
        mMasterDeformGroup= self.d_module['mMasterDeformGroup']    
        mMasterNull = self.d_module['mMasterNull']
        mModuleParent = self.d_module['mModuleParent']
        mPlug_globalScale = self.d_module['mPlug_globalScale']
        _baseNameAttrs = ATTR.datList_getAttrs(mBlock.mNode,'nameList')        
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        ml_ikFullChain = mRigNull.msgList_get('ikFullChainJoints')
        str_blockProfile = mBlock.blockProfile#ATTR.get_enumValueString(_short,'blockProfile')
        
        str_ikEnd = ATTR.get_enumValueString(mBlock.mNode,'ikEnd')        
        str_rigSetup  =  mBlock.getEnumValueString('rigSetup')
       
        b_ikOrientToWorld = mBlock.ikOrientToWorld
    
        #Changing targets - these change based on how the setup rolls through
        mIKControlEnd = mRigNull.getMessageAsMeta('controlIKEnd')
    
        
        ml_controlsToSetup = []
        for msgLink in ['rigJoints','controlIK']:
            ml_buffer = mRigNull.msgList_get(msgLink)
            if ml_buffer:
                log.debug("|{0}| >>  Found: {1}".format(_str_func,msgLink))            
                ml_controlsToSetup.extend(ml_buffer)
    
        #if not self.mConstrainNull.hasAttr('cgmAlias'):
            #self.mConstrainNull.addAttr('cgmAlias','{0}_rootNull'.format(self.d_module['partName']))
        
        mAttachDriver = self.md_dynTargetsParent['attachDriver']
        if not mAttachDriver.hasAttr('cgmAlias'):
            mAttachDriver.addAttr('cgmAlias','{0}_rootDriver'.format(self.d_module['partName']))    
                
            
        #>>  DynParentGroups - Register parents for various controls ============================================
        ml_baseDynParents = []
        ml_endDynParents = self.ml_dynParentsAbove + self.ml_dynEndParents# + [mRoot]
        ml_ikDynParents = []
        
        #Lever =================================================================================================
        if self.b_lever:
            log.debug("|{0}| >> Lever Setup...".format(_str_func))
            #mLeverRigJnt = mRigNull.getMessage('leverRig',asMeta=True)[0]
            mLeverFK = mRigNull.leverFK
            mLimbRoot = mRigNull.limbRoot
            
            ml_targetDynParents = [mLeverFK]# + self.md_dynTargetsParent['attachDriver']+ ml_endDynParents
            #if str_rigSetup not in ['digit']:
            ml_targetDynParents.append(self.md_dynTargetsParent['attachDriver'])
            ml_targetDynParents.extend(ml_endDynParents)
            
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mLimbRoot.mNode,dynMode=0)
            
            log.debug("|{0}| >>  Root Targets...".format(_str_func,mLimbRoot))
            
            if not mLimbRoot.hasAttr('cgmAlias'):
                mLimbRoot.addAttr('cgmAlias','{0}_limbRoot'.format(self.d_module['partName']))
                
            if not mLeverFK.hasAttr('cgmAlias'):
                ATTR.copy_to(mBlock.mNode,_baseNameAttrs[0],mLeverFK.mNode, 'cgmAlias', driven='target')            
                mLeverFK.addAttr('cgmAlias','{0}_lever'.format(self.d_module['partName']))
                    
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
            mDynGroup.rebuild()
            #mDynGroup.dynFollow.p_parent = self.mConstrainNull
            
            log.debug(cgmGEN._str_subLine)        
            ml_baseDynParents.append(mLimbRoot)
            ml_baseDynParents.append(mLeverFK)
            
            if self.b_singleChain:
                log.debug("|{0}| >>  Single chain and lever...".format(_str_func))
                mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mLeverFK.mNode,dynMode=0)
                for mTar in ml_endDynParents:
                    mDynGroup.addDynParent(mTar)
                mDynGroup.rebuild()
                
                
        #pprint.pprint(vars())
        
        #...Root controls ================================================================================
        log.debug("|{0}| >>  Root: {1}".format(_str_func,mRoot))
        mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mRoot.mNode,dynMode=0)
        
        ml_targetDynParents = []
        #if str_rigSetup not in ['digit']:
        ml_targetDynParents = [self.md_dynTargetsParent['attachDriver']]
        #else:
        #    ml_targetDynParents = [mDynGroup.p_parent]
            
        if not mRoot.hasAttr('cgmAlias'):
            mRoot.addAttr('cgmAlias','{0}_root'.format(self.d_module['partName']))
        
        #if str_rigSetup not in ['digit']:
        if self.b_scaleSetupDynSpace or mBlock.root_dynParentScaleMode == 2:
            ml_targetDynParents.extend(self.ml_dynParentsAbove)
            
        ml_targetDynParents.extend(self.ml_dynEndParents)
    
        log.debug("|{0}| >>  Root Targets...".format(_str_func,mRoot))
        #pprint.pprint(ml_targetDynParents)
        
        for mTar in ml_targetDynParents:
            mDynGroup.addDynParent(mTar)
            
        mDynGroup.dynMode = mBlock.root_dynParentMode
        mDynGroup.scaleMode = mBlock.root_dynParentScaleMode
            
        mDynGroup.rebuild()
        
        if self.b_scaleSetupDynSpace:
            # Limb root defaults to its own attachDriver, not the attachPoint driver other blocks use.
            BUILDUTILS.scaleSetup_dynParentDefaultIndex(
                self, mRoot, mDynGroup, mBlock=mBlock, mTarget=mAttachDriver)
            # scaleSpace (only exists when root_dynParentScaleMode is space): parent cog when there is one.
            BUILDUTILS.scaleSetup_dynParentDefaultIndex(
                self, mRoot, mDynGroup, mBlock=mBlock,
                mTarget=self.md_dynTargetsParent.get('cog') or mAttachDriver, attrs=['scaleSpace'])
            for _a in ['space', 'orientTo', 'follow', 'scaleSpace']:
                if mRoot.hasAttr(_a):
                    log.info("|{0}| >> Root default | {1}: {2}".format(
                        _str_func, _a, ATTR.get_enumValueString(mRoot.mNode, _a)))
        else:
            if mBlock.root_dynParentScaleMode == 2 and self.str_rigSetup != 'digit':
                mRoot.scaleSpace = 'puppet'
                ATTR.set_default(mRoot.mNode, 'scaleSpace', 'puppet')
        
        _enum_dynParentMode = mBlock.getEnumValueString('root_dynParentMode')
        if _enum_dynParentMode == 'follow':
            mDynGroup.dynFollow.p_parent = self.mConstrainNull
        
        ml_endDynParents.insert(0, mRoot)
        if self.b_scaleSetupDynSpace and not self.b_lever:
            ml_baseDynParents.append(mRoot)
            
        #mDynGroup.dynFollow.p_parent = self.mConstrainNull
        
        
        
        log.debug(cgmGEN._str_subLine)
        
        
        #...ik controls ==================================================================================
        log.debug("|{0}| >>  IK Handles ... ".format(_str_func))                
        
        ml_ikControls = []
        mControlIK = mRigNull.getMessageAsMeta('controlIK')
        
        if mControlIK:
            mControlIK = mRigNull.controlIK
            ml_ikControls.append(mControlIK)
        if mRigNull.getMessage('controlIKBase'):
            ml_ikControls.append(mRigNull.controlIKBase)
            
        for mHandle in ml_ikControls:
            log.debug("|{0}| >>  IK Handle: {1}".format(_str_func,mHandle))

            if b_ikOrientToWorld:
                BUILDUTILS.control_convertToWorldIK(mHandle)
            
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mHandle,dynMode=0)
            
            
            ml_targetDynParents = copy.copy(ml_baseDynParents)
            if mHandle == mControlIK:
                mParentBank = mRigNull.getMessageAsMeta('bankParentIKDriver')
                if mParentBank:
                    log.debug("|{0}| >>  found parent bank".format(_str_func,mHandle))
                    ml_targetDynParents.insert(0,mParentBank)
                    
                mDynGroup.dynMode = mBlock.ikDynParentMode#0
                
                    
            #if str_rigSetup not in ['digit']:
            ml_targetDynParents.append(self.md_dynTargetsParent['attachDriver'])
            ml_targetDynParents.extend(ml_endDynParents)
            
            ml_targetDynParents.append(self.md_dynTargetsParent['world'])
            ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
        
            if self.b_scaleSetupDynSpace:
                ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
        
            #mDynGroup.dynMode = 2
        
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
            mDynGroup.rebuild()
            #mDynGroup.dynFollow.p_parent = self.mConstrainNull
            
            
            if mHandle == mControlIK:
                if self.b_legMode and mHandle.hasAttr('space'):
                    #_idx = ml_targetDynParents.index( self.dynTargets(puppet))
                    ATTR.set_default(mHandle.mNode,'space','puppet')
            
            
            if mDynGroup.getMessage('dynFollow'):
                mDynGroup.dynFollow.parent = mMasterDeformGroup
                
        log.debug("|{0}| >>  IK targets...".format(_str_func))
        #pprint.pprint(ml_targetDynParents)        
        
        log.debug(cgmGEN._str_subLine)
                  
        
        if mRigNull.getMessage('controlIKMid'):
            log.debug("|{0}| >>  IK Mid Handle ... ".format(_str_func))                
            mHandle = mRigNull.controlIKMid
            
            if b_ikOrientToWorld:
                BUILDUTILS.control_convertToWorldIK(mHandle)
            
            mParent = mHandle.masterGroup.getParent(asMeta=True)
            ml_targetDynParents = []
        
            if not mParent.hasAttr('cgmAlias'):
                mParent.addAttr('cgmAlias','midIKBase')
            
            mPivotResultDriver = mRigNull.getMessage('pivotResultDriver',asMeta=True)
            if mPivotResultDriver:
                mPivotResultDriver = mPivotResultDriver[0]
            ml_targetDynParents = [mParent,mPivotResultDriver]
            
            ml_targetDynParents.append(mControlIK)
                
            ml_targetDynParents.extend(ml_baseDynParents)
            #if str_rigSetup not in ['digit']:
            ml_targetDynParents.extend(ml_endDynParents)        
            #ml_targetDynParents.extend(mHandle.msgList_get('spacePivots',asMeta = True))
        
            if self.b_scaleSetupDynSpace:
                ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
        
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mHandle,dynMode=0)
            #mDynGroup.dynMode = 2
            #if b_ikOrientToWorld:
                #mDynGroup.dynMode = 3#...point
                #mHandle.masterGroup.p_parent = mRigNull.getMessage('ikGroup')[0]
        
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
            mDynGroup.rebuild()
            
            #if b_ikOrientToWorld:
                #mDynGroup.dynFollow.p_parent = self.mConstrainNull
            
            log.debug("|{0}| >>  IK Mid targets...".format(_str_func,mRoot))
            #pprint.pprint(ml_targetDynParents)                
            log.debug(cgmGEN._str_subLine)
        
        if mIKControlEnd:
            if str_ikEnd in ['tipCombo']:
                ml_targetDynParents = []
                #ml_baseDynParents + [self.md_dynTargetsParent['attachDriver']] + ml_endDynParents
                       
                ml_targetDynParents.append(self.md_dynTargetsParent['world'])
                ml_targetDynParents.extend(mIKControlEnd.msgList_get('spacePivots',asMeta = True))
                ml_targetDynParents.insert(0,ml_ikFullChain[-2])            
            
                mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mIKControlEnd,dynMode=0)
                #mDynGroup.dynMode = 2
            
                for mTar in ml_targetDynParents:
                    mDynGroup.addDynParent(mTar)
                mDynGroup.rebuild()            
         
                pass
        
        
        #...rigjoints =================================================================================================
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
                
                for mTar in ml_targetDynParents:
                    mDynGroup.addDynParent(mTar)
                
                mDynGroup.rebuild()
                
                #mDynGroup.dynFollow.p_parent = mRoot
        
        
        #...fk controls ============================================================================================
        log.debug("|{0}| >>  FK...".format(_str_func))                
        ml_fkJoints = self.mRigNull.msgList_get('fkJoints')
        
        for i,mObj in enumerate(ml_fkJoints):
            if i and not mBlock.fkDynParentSetup:
                break
            
            log.debug("|{0}| >>  FK: {1}".format(_str_func,mObj))                        
            ml_targetDynParents = copy.copy(ml_baseDynParents)
            ml_targetDynParents.append(self.md_dynTargetsParent['attachDriver'])
            
            mParent = mObj.masterGroup.getParent(asMeta=True)
            if not mParent.hasAttr('cgmAlias'):
                mParent.addAttr('cgmAlias','{0}_base'.format(mObj.p_nameBase))
            
            if i == 0:
                ml_targetDynParents.append(mParent)
                _mode = 2            
            else:
                ml_targetDynParents.insert(0,mParent)
                _mode = mBlock.fkDynParentMode#1
                
            mParentBank = False
            if i == 0:
                mParentBank = mRigNull.getMessageAsMeta('bankParentFKDriver')
                if mParentBank:
                    ml_targetDynParents.insert(0,mParentBank)
                
            #if str_rigSetup not in ['digit']:
            ml_targetDynParents.extend(ml_endDynParents)
            ml_targetDynParents.extend(mObj.msgList_get('spacePivots',asMeta = True))
    
            if self.b_scaleSetupDynSpace:
                ml_targetDynParents = LISTS.get_noDuplicates(ml_targetDynParents)
    
            mDynGroup = cgmRigMeta.cgmDynParentGroup(dynChild=mObj.mNode, dynMode=_mode)# dynParents=ml_targetDynParents)
            #mDynGroup.dynMode = 2
        
            for mTar in ml_targetDynParents:
                mDynGroup.addDynParent(mTar)
            mDynGroup.rebuild()
            
            if i == 0:
                mDynGroup.dynFollow.p_parent = mRoot
                if self.b_lever and not mParentBank:
                    #_attachPoint = mBlock.getEnumValueString('attachPoint')
                    #_idx = ml_targetDynParents.index( self.md_dynTargetsParent.get(_attachPoint))
                    ATTR.set_default(mObj.mNode,'orientTo',2)
            
            log.debug("|{0}| >>  FK targets: {1}...".format(_str_func,mObj))
            #pprint.pprint(ml_targetDynParents)                
            log.debug(cgmGEN._str_subLine)    
        
    
        
        
        #Lock and hide =================================================================================
        log.debug("|{0}| >> lock and hide..".format(_str_func))
        ml_controls = mRigNull.msgList_get('controlsAll')
        
        BUILDUTILS.controls_lockDown(ml_controls)
        """
        for mCtrl in ml_controls:
            if mCtrl.hasAttr('radius'):
                ATTR.set_hidden(mCtrl.mNode,'radius',True)
            
            for link in 'masterGroup','dynParentGroup','aimGroup','worldOrient':
                if mCtrl.getMessage(link):
                    mCtrl.getMessageAsMeta(link).dagLock(True)"""
        
        if not mBlock.scaleSetup:
            log.debug("|{0}| >> No scale".format(_str_func))
            ml_controlsToLock = copy.copy(ml_controls)
            if self.b_squashSetup:
                ml_handles = self.mRigNull.msgList_get('handleJoints')
                for mHandle in ml_handles:
                    ml_controlsToLock.remove(mHandle)
                for i in list(self.md_roll.keys()):
                    mControlMid = mRigNull.getMessageAsMeta('controlSegMidIK_{0}'.format(i))
                    if mControlMid:
                        ml_controlsToLock.remove(mControlMid)
                    
                    
            for mCtrl in ml_controlsToLock:
                if mCtrl == mSettings:
                    continue
                ATTR.set_standardFlags(mCtrl.mNode, ['scale'])
                
        for mJnt in ml_blendJoints:
            mJnt.dagLock(True)
            
        self.mDeformNull.dagLock(True)
        
        
        #Defaults/settings =================================================================================
        log.debug("|{0}| >> Settings...".format(_str_func))
        mSettings.visRoot = 0
        mSettings.visDirect = 0
        
        ml_handleJoints = mRigNull.msgList_get('handleJoints')
        if ml_handleJoints:
            if not self.md_rollMulti.get(i):
                ATTR.set_default(ml_handleJoints[0].mNode, 'stable_0', 0.0)
                ml_handleJoints[0].stable_0 = 0.0
            else:
                ATTR.set_default(ml_handleJoints[0].mNode, 'stable_0', 1.0)
                ml_handleJoints[0].stable_0 = 1.0
            
        if 'leg' in str_blockProfile or str_ikEnd in ['pad','foot']:
            log.debug("|{0}| >> 'leg' setup...".format(_str_func))
            
            if mSettings.hasAttr('FKIK'):
                ATTR.set_default(mSettings.mNode, 'FKIK', 1.0)
                mSettings.FKIK = 1.0
                
                mControlIK.resetAttrs()
                
        if self.b_lever:
            ml_fkJoints[0].resetAttrs()
            
        
        
        if mBlock.addLeverEnd:
            log.debug("|{0}| >> Quad setup...".format(_str_func))            
            mIKBallRotationControl = mRigNull.getMessageAsMeta('controlBallRotation')
            ATTR.set_default(mControlIK.mNode, 'extendIK', 1.0)
            mControlIK.extendIK = 1.0        
        
        
        #Close out ===============================================================================================
        mRigNull.version = self.d_block['buildVersion']
        mBlock.blockState = 'rig'
        mBlock.UTILS.set_blockNullFormState(mBlock)
        self.UTILS.rigNodes_store(self)
        
        #cgmGEN.func_snapShot(vars())
        return
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        

@cgmGEN.Timer
def rigDelete2(self):
    try:
        _str_func = 'rigDelete'    
        self.template = False
        self.noTransFormNull.template=True
        
        ml_controls = mRigNull.msgList_get('controlsAll')
        for mCtrl in ml_controls:
            log.debug("|{0}| >> Processing: {1}".format(_str_func,mCtrl))
            mDynGroup = mCtrl.getMessageAsmeta('dynParentGroup')
            if mDynGroup:
                mDynGroup.doPurge()
            
        
                ml_spacePivots = mCtrl.msgList_get('spacePivots')
                if ml_spacePivots:
                    for mObj in ml_spacePivots:
                        log.debug("|{0}| >> SpacePivot: {1}".format(_str_func,mObj)) 
                
        for link in ['constraintGroup','constrainGroup','masterGroup']:
            mGroup = mObj.getMessageAsMeta(link)
            if mGroup:
                mGroup.delete()
                break
                
        
        return True
    except Exception as err:
        raise cgmGEN.cgmExceptCB(Exception,err,msg=vars())

    
@cgmGEN.Timer
def build_proxyMesh(self, forceNew = True, puppetMeshMode = False, skin = False):
    """
    Build our proxyMesh
    """
    try:
        _short = self.p_nameShort
        _str_func = '[{0}] > build_proxyMesh'.format(_short)
        log.info(cgmGEN.logString_sub(_str_func, 'start | puppetMeshMode={0} skin={1}'.format(
            puppetMeshMode, skin)))
      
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
        ml_formHandles = mBlock.msgList_get('formHandles',asMeta = True)
        
        if not ml_rigJoints:
            raise ValueError("No rigJoints connected")
        
        #print.pprint(ml_rigJoints)
        
        
        #>> If proxyMesh there, delete -------------------------------------------------------------------------- 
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
            if not mBlock.proxyBuild:
                log.info(cgmGEN.logString_msg(_str_func, 'proxyBuild off — skip proxy mesh'))
                return 
            
        #Figure out our rig joints --------------------------------------------------------
        _str_rigSetup = mBlock.getEnumValueString('rigSetup')
        _str_ikEnd = mBlock.getEnumValueString('ikEnd')
        _str_proxyEnd = mBlock.getEnumValueString('proxyEnd')
        
        #Mesh build logic...
        _buildMesh = True
        if puppetMeshMode and ml_proxyExisting:
            _buildMesh = False
            ml_segProxy = ml_proxyExisting        
        
        if _buildMesh:
            log.warning("|{0}| >> building mesh...".format(_str_func))                        
            mToe = False
            mBall = False
            int_handleEndIdx = -1
            mEnd = False
            ml_rigJointsBase = copy.copy(ml_rigJoints)
            
            l= []
            
            if _str_proxyEnd in ['foot']:
                if mBlock.addToe == 2:
                    mToe = ml_rigJoints.pop(-1)
                    log.debug("|{0}| >> mToe: {1}".format(_str_func,mToe))
                    int_handleEndIdx -=1
                if mBlock.addBall == 2:
                    mBall = ml_rigJoints.pop(-1)
                    log.debug("|{0}| >> mBall: {1}".format(_str_func,mBall))        
                    int_handleEndIdx -=1


                else:
                    log.info('default...')
                    mEnd = ml_rigJoints[-1]
                    
            
            log.info("|{0}| >> Handles Targets: {1}".format(_str_func,ml_rigJoints))            
            log.info("|{0}| >> End idx: {1} | {2}".format(_str_func,int_handleEndIdx,
                                                           int_handleEndIdx))                
                
            
            # Create ---------------------------------------------------------------------------
            _extendToStart = True
            _blockProfile = mBlock.blockProfile
            _ballBase = False
            _ballMode = False
            if mBlock.proxyGeoRoot:
                _ballMode = mBlock.getEnumValueString('proxyGeoRoot')
                _ballBase=True
            
                    
            if mBlock.addLeverBase < 2:
                _extendToStart = False
                
            
            _extendToEnd = False
            _proxyLoft = mBlock.getEnumValueString('proxyLoft')
            if _proxyLoft == 'toEnd':
                _extendToEnd = True
            elif _proxyLoft == 'toStart':
                _extendToStart = True
            elif _proxyLoft == 'toBoth':
                _extendToEnd = True
                _extendToStart = True
                
            mPivotHelper = ml_formHandles[-1].getMessage('pivotHelper',asMeta=1)
            if mPivotHelper:
                _extendToEnd = True

            
            ml_clav = []
            ml_casters = copy.copy(ml_rigJoints)

            log.info(cgmGEN.logString_sub(_str_func, 'proxy mesh plan'))
            log.info(cgmGEN.logString_msg(
                _str_func,
                'block={0} | profile={1} | proxyGeoCap={2} | proxyLoft={3} | proxyEnd={4} | '
                'proxyGeoRoot={5} | rigJoints={6} | extendToStart={7} | extendCastSurface={8} | '
                'ballBase={9} ballMode={10} | pivotHelper={11}'.format(
                    mBlock.p_nameShort,
                    _blockProfile,
                    mBlock.getEnumValueString('proxyGeoCap') if mBlock.hasAttr('proxyGeoCap') else 'n/a',
                    _proxyLoft,
                    _str_proxyEnd,
                    _ballMode if mBlock.proxyGeoRoot else 'off',
                    len(ml_casters),
                    _extendToStart,
                    _extendToEnd,
                    _ballBase,
                    _ballMode,
                    bool(mPivotHelper))))

            #pprint.pprint(vars())
            ml_segProxy = cgmMeta.validateObjListArg(mBlock.atUtils('mesh_proxyCreate',
                                                                    ml_casters,
                                                                    ballBase = _ballBase,
                                                                    ballMode = _ballMode,
                                                                    reverseNormal=0,#mBlock.loftReverseNormal,
                                                                    extendCastSurface = _extendToEnd,
                                                                    hardenEdges = self.proxyHardenEdge,

                                                                    extendToStart=_extendToStart),#_extendToStart),
                                                     'cgmObject')
            
            
            #if ml_clav:
                #ml_segProxy = [ml_clav[0]] + ml_segProxy
            
            
            if mPivotHelper and mBlock.blockProfile not in ['arm'] and _str_proxyEnd in ['foot']:
                if mEnd:ml_rigJoints.append(mEnd)#...add this back
                
                log.info("|{0}| >> foot ".format(_str_func))
    
                mMesh = ml_segProxy.pop(-1)
    
                #...cut it up
                if mBall:
                    mHeelMesh = mMesh.doDuplicate(po=False)
                    mBallMesh = mMesh.doDuplicate(po=False)
                    
                    mc.polyCut(mBallMesh.getShapes()[0],
                               ch=0, pc=mBall.p_position,
                               ro=mBall.p_orient, deleteFaces=True)
                    mc.polyCloseBorder(mBallMesh.mNode)
                    
                    mBallLoc = mBall.doLoc()
                    mc.rotate(0, 180, 0, mBallLoc.mNode, r=True, os=True, fo=True)
                    mc.polyCut(mHeelMesh.getShapes()[0],
                               ch=0, pc=mBall.p_position,
                               ro=mBallLoc.p_orient, deleteFaces=True)
                    mc.polyCloseBorder(mHeelMesh.mNode)
                    mBallLoc.delete()
    
                    #Add a ankleball --------------------------------------------------------------
                    ml_segProxy.append(mHeelMesh)
                    
                    
                    
                    #toe -----------------------------------------------------------------------------
                    if mToe:
                        mToeMesh = mBallMesh.doDuplicate(po=False)
                        
                        mToeLoc = mToe.doLoc()
                        mc.rotate(0, 180, 0, mToeLoc.mNode, r=True, os=True, fo=True)
                        
                        mc.polyCut(mBallMesh.getShapes()[0],
                                   ch=0, pc=mToe.p_position,
                                   ro=mToeLoc.p_orient, deleteFaces=True)
                        mc.polyCloseBorder(mBallMesh.mNode)
                        
    
                        mc.polyCut(mToeMesh.getShapes()[0],
                                   ch=0, pc=mToe.p_position,
                                   ro=mToe.p_orient, deleteFaces=True)
                        mc.polyCloseBorder(mToeMesh.mNode)                    
                        mToeLoc.delete()
                        
                        
                        ml_segProxy.append(mBallMesh)
                        ml_rigJoints.append(mBall)
                        ml_segProxy.append(mToeMesh)
                        ml_rigJoints.append(mToe)
                    else:
                        #ball --------------------------------------------------------------------------
                        log.debug("|{0}| >> ball... ".format(_str_func))            
                        ml_segProxy.append(mBallMesh)
                        ml_rigJoints.append(mBall)                    
                        
                    mMesh.delete()
                else: 
                    #_mesh = mc.polyUnite([mMesh.mNode,ml_segProxy[-1].mNode], ch=False )[0]
                    #mMesh = cgmMeta.validateObjArg(_mesh)                
                    #ml_segProxy[-1] = mMesh            
                    ml_segProxy.append(mMesh)#...add back
                
                

            
        
        if directProxy:
            log.debug("|{0}| >> directProxy... ".format(_str_func))
            _settings = mRigNull.settings.mNode
        
        
        ml_united = []
        
        if puppetMeshMode:
            log.debug("|{0}| >> puppetMesh setup... ".format(_str_func))
            ml_moduleJoints = mRigNull.msgList_get('moduleJoints')
            
            for i,mGeo in enumerate(ml_segProxy):
                log.debug("{0} : {1}".format(mGeo, ml_moduleJoints[i]))
                
                if ml_proxyExisting:
                    mGeo = ml_proxyExisting[i].doDuplicate(po=False)
                    mGeo.p_parent = False
                    ATTR.break_connection(mGeo.mNode,'v')
                    mGeo.v = True

                ml_united.append(mGeo)
                
                if skin:
                    MRSPOST.skin_mesh(mGeo,[ml_moduleJoints[i]])
                else:
                    mGeo.p_parent = ml_moduleJoints[i]
                    mGeo.doStore('cgmName',str_partName)
                    BLOCKUTILS.nameRoot_tagPartNode(mBlock, mGeo)
                    mGeo.addAttr('cgmIterator',i+1)
                    mGeo.addAttr('cgmType','proxyPuppetGeo')
                    mGeo.doName()
                #CORERIG.color_mesh(mGeo.mNode,'puppetmesh')                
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
                
            
            if not skin:
                BLOCKUTILS.puppetMesh_normalCheck(ml_segProxy)
            mRigNull.msgList_connect('puppetProxyMesh', ml_segProxy)
            return ml_segProxy
        
        
        for i,mGeo in enumerate(ml_segProxy):
            log.debug("{0} : {1}".format(mGeo, ml_rigJointsBase[i]))
            mGeo.parent = ml_rigJointsBase[i]
            #ATTR.copy_to(ml_rigJoints[0].mNode,'cgmName',mGeo.mNode,driven = 'target')
            mGeo.doStore('cgmName',str_partName)
            BLOCKUTILS.nameRoot_tagPartNode(mBlock, mGeo)
            
            mGeo.addAttr('cgmIterator',i+1)
            mGeo.addAttr('cgmType','proxyGeo')
            mGeo.doName()
            
            if directProxy:
                CORERIG.shapeParent_in_place(ml_rigJointsBase[i].mNode,mGeo.mNode,True,True)
                CORERIG.colorControl(ml_rigJointsBase[i].mNode,_side,'main',directProxy=True)
                for mShape in ml_rigJointsBase[i].getShapes(asMeta=True):
                    #mShape.overrideEnabled = 0
                    mShape.overrideDisplayType = 0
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
        return ml_segProxy
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


@cgmGEN.Timer
def switchMode(self,mode = 'fkOn'):
    try:
        _str_func = 'switchMode'
        log.debug("|{0}| >> mode: {1} ".format(_str_func,mode)+ '-'*80)
        log.debug("{0}".format(self))
        
        _mode = mode.lower()
        
        if _mode not in ['iksnap','iksnapall']:#If we don't 
            log.debug("|{0}| >> Standard call. Passing back...".format(_str_func))
            return self.atUtils('switchMode',mode,True)
        
        log.debug("|{0}| >> Special call. Processing...".format(_str_func))
        
        mRigNull = self.rigNull
        mSettings = mRigNull.settings
        
        if not mRigNull.getMessage('controlIK'):
            return log.debug("|{0}| >> No IK mode detected ".format(_str_func))
        if MATH.is_float_equivalent(mSettings.FKIK,1.0):
            return log.debug("|{0}| >> Already in IK mode ".format(_str_func))
        
        mControlIK = mRigNull.controlIK
        mControlMid = False
        mControlIKBase = False
        
        ml_ikJoints = mRigNull.msgList_get('ikJoints')
        ml_blendJoints = mRigNull.msgList_get('blendJoints')
        
        #Find our ball and toe ===========================================================
        mBall = False
        mToe = False
        _str_orient = 'zyx'
        d_ball = {}
        d_toe = {}
        mBallControl = None
        mToeControl = None
        mBallHingeControl = None
        
        #Joint cgmName carries the block name modifier folded in (e.g. ball_upper)
        #self is the module here; the modifier lives on the block (absent block = unmodified names, e.g. rig-only scene)
        mBlock = self.getMessageAsMeta('rigBlock')
        if mBlock:
            _cgmName_ball = BLOCKUTILS.nameBase_fold(mBlock,'ball')
            _cgmName_toe = BLOCKUTILS.nameBase_fold(mBlock,'toe')
        else:
            log.info("|{0}| >> No rigBlock linked on {1}. Matching ball/toe by 'ball'/'toe' or 'ball_*'/'toe_*' prefix".format(_str_func,self.p_nameShort))
            _cgmName_ball = None
            _cgmName_toe = None
        log.debug("|{0}| >> ball/toe lookup cgmNames: {1} | {2}".format(_str_func,_cgmName_ball,_cgmName_toe))
        for mJnt in ml_ikJoints:
            _cgmName = mJnt.getMayaAttr('cgmName')
            if (_cgmName == _cgmName_ball) if mBlock else (_cgmName == 'ball' or str(_cgmName).startswith('ball_')):
                mBall = mJnt
                log.debug("|{0}| >> mBall found: {1}".format(_str_func,mBall))
                mBallBlend = mBall.getMessage('blendJoint',asMeta=1)[0]
                log.debug("|{0}| >> mBallBlend found: {1}".format(_str_func,mBallBlend))
                
                mBallControl = mRigNull.getMessageAsMeta('controlIKBall')
                mBallHingeControl = mRigNull.getMessageAsMeta('controlIKBallHinge')
                
                if not mBallHingeControl:
                    d_ball = {'attrs':['x','y','z'],
                              'drivers':['ballLift','ballSide','ballTwist'],
                              'match':[v for v in mBallBlend.rotate]}
                            
            elif (_cgmName == _cgmName_toe) if mBlock else (_cgmName == 'toe' or str(_cgmName).startswith('toe_')):
                mToe = mJnt
                log.debug("|{0}| >> mToe found: {1}".format(_str_func,mToe))
                mToeBlend = mToe.getMessage('blendJoint',asMeta=1)[0]
                log.debug("|{0}| >> mToeBlend found: {1}".format(_str_func,mToeBlend))
                
                mToeControl = mRigNull.getMessageAsMeta('controlIKToe')
                
                if not mToeControl:
                    d_toe = {'attrs':['x','y','z'],
                             'drivers':['toeLift','toeSide','toeTwist'],
                             'match':[v for v in mToeBlend.rotate]}            
                
        ml_controls = [mControlIK]
        md_controls = {}        
        md_locs = {}
        if mRigNull.getMessage('controlIKBase'):
            mControlIKBase = mRigNull.controlIKBase
            ml_controls.append(mControlIKBase)
        if mRigNull.getMessage('controlIKMid'):
            mControlMid = mRigNull.controlIKMid
            ml_controls.append(mControlMid)
            #mid_point = IK.get_midIK_basePos(ml_blendJoints,'y+', markPos=True)
        
        for mCtrl in mBallHingeControl,mBallControl,mToeControl:
            if mCtrl:
                ml_controls.append(mCtrl)
        
        #ml_handleJoints = mRigNull.msgList_get('handleJoints')
        #if ml_handleJoints:
        #    ml_controls.extend(ml_handleJoints)
        
    
        md_datPostCompare = {}
        for i,mObj in enumerate (ml_blendJoints):
            md_datPostCompare[i] = {}
            md_datPostCompare[i]['pos'] = mObj.p_position
            md_datPostCompare[i]['orient'] = mObj.p_orient
    
        #IKsnapAll ========================================================================
        if _mode == 'iksnapall':
            log.debug("|{0}| >> ik snap all prep...".format(_str_func))
            mSettings.visDirect=True
            ml_rigLocs = []
            ml_rigJoints = mRigNull.msgList_get('rigJoints')
            for i,mObj in enumerate(ml_rigJoints):
                ml_rigLocs.append( mObj.doLoc(fastMode = True) )
                
            ml_handleLocs = []
            ml_handleJoints = mRigNull.msgList_get('handleJoints')
            for i,mObj in enumerate(ml_handleJoints):
                ml_handleLocs.append( mObj.doLoc(fastMode = True) )        
    
        #Main IK control =====================================================================
    
        #dat we need
        #We need to store the blendjoint target for the ik control or loc it
        for i,mCtrl in enumerate(ml_controls):
            
            if mCtrl in [mBallHingeControl]:
                mCtrl.resetAttrs(transformsOnly = True)
                continue
            #if mCtrl in ml_handleJoints:
            #    md_locs[i] = mCtrl.doLoc(fastMode=True)
            #    md_controls[i] = mCtrl                
            if mCtrl.getMessage('switchTarget'):
                mCtrl.resetAttrs(transformsOnly = True)
                md_locs[i] = mCtrl.switchTarget.doLoc(fastMode=True)
                md_controls[i] = mCtrl
            else:
                raise ValueError("mCtrl: {0}  missing switchTarget".format(mCtrl))
            
    
        mSettings.FKIK = 1
        log.debug(cgmGEN.logString_sub(_str_func,"Snapping") )
        for ii in range(len(ml_blendJoints)):
            for i,mObj in enumerate(ml_controls):
                mLoc = md_locs.get(i)
                if not mLoc:
                    log.warning("Missing loc: {}".format(mObj))
                    continue            
                log.debug(cgmGEN.logString_msg(_str_func,"{0} | {1}".format(i,md_controls[i])))
                SNAP.go(mObj.mNode,mLoc.mNode)
                
                
        for i,mLoc in list(md_locs.items()):
            mLoc.delete()
            
        #if mControlMid:
            #mControlMid.p_position = mid_point
            
            
        if d_ball:
            for i in range(3):
                _a = d_ball['attrs'][i]
                _driver = d_ball['drivers'][i]
                _match = d_ball['match'][i]
                CORERIGGEN.matchValue_iterator(drivenObj = mBallBlend.mNode,
                                               drivenAttr = "r{0}".format(_a),
                                               driverAttr = "{0}.{1}".format(mControlIK.mNode, _driver),
                                               matchValue = _match,
                                               maxIterations=40)
        if d_toe:
            for i in range(3):
                _a = d_toe['attrs'][i]
                _driver = d_toe['drivers'][i]
                _match = d_toe['match'][i]
                CORERIGGEN.matchValue_iterator(drivenObj = mToeBlend.mNode,
                                               drivenAttr = "r{0}".format(_a),
                                               driverAttr = "{0}.{1}".format(mControlIK.mNode, _driver),
                                               matchValue = _match,
                                               maxIterations=40)
    
        #IKsnapAll close========================================================================
        if _mode == 'iksnapall':
            log.debug("|{0}| >> ik snap all end...".format(_str_func))
            
            
            for ii in range(2):
                for i,mObj in enumerate(ml_handleJoints):
                    SNAP.go(mObj.mNode,ml_handleLocs[i].mNode)
                    if ii==1:
                        ml_handleLocs[i].delete()
    
            for i,mObj in enumerate(ml_rigJoints):
                SNAP.go(mObj.mNode,ml_rigLocs[i].mNode)
                ml_rigLocs[i].delete()
            log.warning("mode: {0} | Direct controls vis turned on for mode.".format(_mode))
            
        #Pose compare =========================================================================
        for i,v in list(md_datPostCompare.items()):
            mBlend = ml_blendJoints[i]
            dNew = {'pos':mBlend.p_position, 'orient':mBlend.p_orient}
    
            if DIST.get_distance_between_points(md_datPostCompare[i]['pos'], dNew['pos']) > .05:
                log.warning("|{0}| >> [{1}] pos blend dat off... {2}".format(_str_func,i,mBlend))
                log.warning("|{0}| >> base: {1}.".format(_str_func,md_datPostCompare[i]['pos']))
                log.warning("|{0}| >> base: {1}.".format(_str_func,dNew['pos']))
    
            if not MATH.is_vector_equivalent(md_datPostCompare[i]['orient'], dNew['orient'], places=2):
                log.warning("|{0}| >> [{1}] orient blend dat off... {2}".format(_str_func,i,mBlend))
                log.warning("|{0}| >> base: {1}.".format(_str_func,md_datPostCompare[i]['orient']))
                log.warning("|{0}| >> base: {1}.".format(_str_func,dNew['orient']))
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        
    
def snapBall(self,driven = 'L_ball_blend_frame',
             target = 'L_ball_blend_frame_fromTarget_loc',
             handle = 'L_ankle_ik_anim'):
    try:
        _str_func = 'snapBall'
        log.debug("|{0}| >>".format(_str_func)+ '-'*80)
        log.debug("{0}".format(self))
        
        #Get data -----------------------------------------------------------
        mDriven = cgmMeta.validateObjArg(driven)
        mTarget = cgmMeta.validateObjArg(target)
        mHandle = cgmMeta.validateObjArg(handle)
        
        d_targetDat = {'v':[]}
        
        d_drivers = {'x':'ballLift',
                     'y':'ballSide',
                     'z':'ballTwist'}
        
        v_targets = [-34.242,0,0]#...store rotation before we turn off fk
                       
        #for a in 'xyz':
            #d_targetDat['v'].append(MATH.get_obj_vector(target, "{0}+".format(a)))
        
        #pprint.pprint(vars())
        
        _d  = {'matchObj' : None,
               'matchAttr' : None,
               'drivenObj' : 'L_ball_blend_frame',
               'drivenAttr' : 'rx',
               'driverAttr' : 'L_ankle_ik_anim.ballLift', 
               'minIn' : -179, 'maxIn' : 179, 'maxIterations' : 40, 'matchValue' : -63.858}
        CORERIGGEN.matchValue_iterator(**_d)    
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


def get_handleIndices(self):
    try:
        _str_func = 'get_handleIndices'
        log.debug("|{0}| >>  {1}".format(_str_func,self)+ '-'*80)
        
        idx_start = 0
        idx_end = -1
        
        if self.getMessage('formLeverHandle'):
            log.debug("|{0}| >> lever base".format(_str_func))
            idx_start +=1
    
        str_ikEnd = ATTR.get_enumValueString(self.mNode,'ikEnd')
        log.debug("|{0}| >> IK End: {1}".format(_str_func,format(str_ikEnd)))
        

        #if self.addLeverEnd:
        #    idx_end -=1
        if str_ikEnd in ['foot','pad']:
            if self.addBall == 2:
                idx_end -=1
            if self.addToe == 2:
                idx_end -=1
                
            
        """elif str_ikEnd in ['tipEnd','tipBase','tipCombo']:
            log.debug("|{0}| >> tip setup...".format(_str_func))        
            if str_ikEnd == 'tipEnd':
                self.b_ikNeedEnd = True
                log.debug("|{0}| >> Need IK end joint".format(_str_func))
            elif str_ikEnd == 'tipBase':
                idx_end -=1"""
                
        if self.addLeverEnd:
            idx_end -=1
                
        return idx_start,idx_end
    except Exception as err:cgmGEN.cgmExceptCB(Exception,err,localDat=vars())        


# segmentType bezier: per-section bezierIKSubControls_{i}; aggregate bezierIKSubControls,
# controlsSegmentBezier (pickwalk) written in rig_controls closeout.

d_controlDat_links = {
    'fk' : ['leverFK','fkJoints','controlsFK','controlFK','controlFKReverse'],
    'ik' : ['leverFK',
            'controlIKBase',
            'controlIKMid',
            'controlIKEnd','controlIK',
            'controlBallRotation','leverIK',
            'controlIKBallHinge','controlIKBall','controlIKToe',
            'controlIKMid','leverIK','eyeLookAt','lookAt',
            'ikBase'],
    'root' : ['cog','rigRoot','limbRoot'],
    # Replaces module_utils default (must keep handleJoints/controlSegMidIK). controlsSegmentBezier (mains+subs)
    # is listed so mirror_verify's moduleSet rewire (controls_getDat) discovers bezier segment controls.
    'segmentHandle' : ['handleJoints','controlSegMidIK','controlsSegmentBezier'],
}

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
    md['fk'] = checkList(d_controlDat_links['fk'])
    
    md['noHide'] = md['root'] + md['settings']
    
    #IK...
    md['ik'] = checkList(d_controlDat_links['ik'])
    #seg... (bezier roll pickwalk on controlsSegmentBezier — build-time msgList only)
    md['segmentHandles'] = BEZIERIKBLOCK.controller_getDat_limb_segment_handles_lane(
        mRigNull)

    return md











