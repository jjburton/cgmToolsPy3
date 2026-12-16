"""
------------------------------------------
shared_data: cgm.core.lib.shared_data
Author: Josh Burton
email: cgmonks.info@gmail.com
Website : https://github.com/jjburton/cgmTools/wiki
------------------------------------------
"""
__MAYALOCAL = 'CORESHARE'

l_cgmNameOrder = ('cgmNameRoot',#MRS name root: front-of-name token (Feature_MRSNameRoot.md)
                  'cgmDirection',
                  'cgmDirectionModifier',
                  'cgmPosition',
                  'cgmPositionModifer',
                  'cgmName',
                  'cgmNameModifier',
                  'cgmIterator',
                  'cgmTypeModifier',
                  'cgmType')

str_nameDivider = '_'

defaultTextFont = 'Arial'

d_shortNames = {'module':'part',
                'modules':'parts',
                
                ### Types
                
                'blendShapeGeo':'bsGeo',
                'object':'obj',
                
                
                ### General acgmreviations
                'left':'L' ,
                'right':'R' ,
                'center':'CTR',
                'front':'FRNT',
                'upper':'UPR',
                'lower':'LWR',
                'back':'BCK',
                'top':'TOP',
                'hind':'HND',
                'rear':'REAR',
                'bottom':'BTM',
                'blendShape':'bs',
                'quickSelectSet':'qss',
                'characterSet':'cs',
                'template':'tmpl',

                'controlMaster':'all',

                #Arms
                'clavicle':'clav',
                'upperArm':'uprArm',
                'lowerArm':'lwrArm',
                
                #Leg
                'upperLeg':'uprLeg',
                'lowerLeg':'lwrLeg',
                
                #Digits
                'finger1':'thumb',
                'finger2':'index',
                'finger3':'middle',
                'finger4':'ring',
                'finger5':'pinky',
                'toe1':'big',
                'toe2':'index',
                'toe3':'middle',
                'toe4':'ring',
                'toe5':'pinky',
                }
                
                
                

d_cgmTypes = {### Custom Types
              'null':'null',
              'object':'obj',
              'skinCluster':'skinNode',
              'blendShapeGeo':'bsGeo',
              'group':'grp',
              ### Controls
              'controlMaster':'placer',
              'controlAnim':'anim',
              
              ### Sets
              'quickSelectSet':'qss',
              'characterSet':'cs',
              
              ### Maya Types
              'camera':'cam',
              'transform':'group',
              'locator':'loc',
              
              
              'subdiv':'subGeo',
              'mesh':'geo',
              'nurbsCurve':'crv',
              'nurbsSurface':'surf',
              
              
              'ambientLight':'ambLt',
              'spotLight':'sptLt',
              'pointLight':'pntLt',
              
              
              'joint':'jnt',
              'skinJoint':'sknJnt',
              'rigJoint':'rigJnt',
              'ikHandle':'ikH',
              'ikEffector':'ikE',
              
              
              ###Contraints
              'orientConstraint':'orConst',
              'parentConstraint':'prntConst',
              'pointConstraint':'pntConst',
              'aimConstraint':'aimConst',
              'scaleConstraint':'scConst',
              'geometryConstraint':'geoConst',
              'normalConstraint':'normConst',
              'tangentConstraint':'tangConst',
              'poleVectorConstraint':'pvConst',
              
              
              ### Nodes
              'pointOnSurfaceInfoNode':'posInfoNode',
              'frameCacheNode':'fCacheNode',
              'plusMinusAverageNode':'pmAvNode',
              'closestPointOnSurfaceNode':'cPntOnSurfNode',
              'blendShapeNode':'bsNode',
              'multiplyDivideNode':'mdNode',
              'remapNode':'remapNode',
              'reverseNode':'revNode'}


# Maya 2026+ may report abbreviated utility node names from objectType().
d_mayaNodeType_canonical = {
    'addDL': 'addDoubleLinear',
    'multDL': 'multDoubleLinear',
}


#>>> Attributes
#==================================================================
_d_attrCategoryLists = {'transform':('translateX','translateY','translateZ',
                                     'rotateX','rotateY','rotateZ',
                                     'scaleX','scaleY','scaleZ','visibility'),
                        'joint':('rotateOrder','rotateAxisX','rotateAxisY','rotateAxisZ',
                                 'inheritsTransform','drawStyle','radius',
                                 'jointTypeX','jointTypeY','jointTypeZ',
                                 'stiffnessX','stiffnessY','stiffnessZ',
                                 'preferredAngleX','preferredAngleY','preferredAngleZ',
                                 'jointOrientX','jointOrientY','jointOrientZ','segmentScaleCompensate','showManipDefault',
                                 'displayHandle','displayLocalAxis','selectHandleX','selectHandleY','selectHandleZ'),
                        'objectDisplayAttrs':('visibility','template','lodVisibility'),
                        'curveShapeAttrs':('intermediateObject','dispCV','dispEP','dispHull','dispGeometry'),
                        'locatorShape':('localPositionX','localPositionY','localPositionZ',
                                        'localScaleX','localScaleY','localScaleZ'),
                        'overrideAttrs':('overrideEnabled','overrideDisplayType',
                                         'overrideLevelOfDetail','overrideShading',
                                         'overrideTexturing','overridePlayback',
                                         'overrideVisibility','overrideColor')}
_d_attrTypes_toShort = {'matrix':'mtrx','float':'fl','double':'d','double3':'d3','string':'str','long':'int','float3':'fl3',
                        'message':'msg','doubleLinear':'dl','doubleAngle':'da','TdataCompound':'Tdata'}

#>>> Naming
#==================================================================
_d_node_to_suffix = {'follicle':'foll','curveInfo':'crvInfo','condition':'condNode','multiplyDivide':'mdNode','pointOnSurfaceInfo':'posInfoNode','closestPointOnSurface':'cPntOnSurfNode','closestPointOnMesh':'cPntOnMeshNode','plusMinusAverage':'pmAvNode','frameCache':'fCacheNode','surfaceInfo':'surfInfo'}


#>>> Positional data
#===================================================================
_d_rotateOrder_to_index = {'xyz':0,'yzx':1 ,'zxy':2 ,'xzy':3 ,'yxz':4,'zyx':5,'none':6}
_d_rotateOrder_from_index = {0: 'xyz', 1: 'yzx', 2: 'zxy', 3: 'xzy', 4: 'yxz', 5: 'zyx', 6: 'none'}

_d_pivotArgs = {'rp':('rp','r','rotate','rotatePivot','pivot'),
                'sp':('scale','s','scalePivot'),
                'local':('l','translate'),
                'boundingBox':('bb','bbCenter'),
                'axisBox':('ab','axisbox'),
                'closestPoint':('cpos','closest','closestPoint')}
_d_spaceArgs = {'object':('os','objectSpace','o'),'world':('w','worldSpace','ws'),'local':('l','translate')}



#>>> Axis data
#===================================================================
_d_axisToJointOrient = {'x+':{'y+':(0,-90,0),
                              'z+':(-90,-90,0),
                              'y-':(180,-90,0),
                              'z-':(90,-90,0)},
                        'x-':{'y+':(0,90,0),
                              'z+':(0,90,90),
                              'y-':(90,90,-90),
                              'z-':(0,90,-90)},
                        'y+':{'x+':(90,0,90),
                              'z+':(90,0,180),
                              'x-':(90,0,-90),
                              'z-':(90,0,0)},
                        'y-':{'x+':(-90,0,90),
                              'z+':(-90,0,0),
                              'x-':(-90,0,-90),
                              'z-':(-90,0,180)},
                        'z+':{'x+':(0,0,90),
                              'y+':(0,0,0),
                              'x-':(0,0,-90),
                              'y-':(0,0,180)},
                        'z-':{'x+':(0,180,-90),
                              'y+':(0,180,0),
                              'x-':(180,0,-90),
                              'y-':(180,0,0)},
                        }

_d_axis_string_to_vector = {'x+':(1,0,0),
                            'x-':(-1,0,0),
                            'y+':(0,1,0),
                            'y-':(0,-1,0),
                            'z+':(0,0,1),
                            'z-':(0,0,-1)}

# ikSplineSolver dForwardAxis (positive x=0 … negative z=5)
_d_simple_axis_to_ikSpline_forward_axis_enum = {
    'x+': 0, 'x-': 1, 'y+': 2, 'y-': 3, 'z+': 4, 'z-': 5,
}
# dWorldUpAxis — not the same enum order (includes closest*); use listEnum when possible.
# Typical: positiveY=0, negativeY=1, closestY=2, positiveZ=3, … (varies by Maya version).
_d_simple_axis_to_ikSpline_worldUp_axis_enum = {
    'y+': 0, 'y-': 1, 'z+': 3, 'z-': 4,
    'x+': 0, 'x-': 1,
}
# Back-compat alias (forward only — do not use for dWorldUpAxis)
_d_simple_axis_to_ikSpline_twist_axis_enum = _d_simple_axis_to_ikSpline_forward_axis_enum
# dWorldUpType enum: 4 = Object Rotation Up (Start/End) — see Maya ikHandle node docs
_ikSpline_worldUpType_objectRotationUpStartEnd = 4
# dTwistValueType on ikSpline handles — Maya ikHandle node docs
_ikSpline_dTwistValueType_startEnd = 1
_ikSpline_dTwistValueType_startEndRamped = 2

_d_axis_vector_to_string = {'(1,0,0)':'x+',
                           '(-1,0,0)':'x-',
                           '(0,1,0)':'y+',
                           '(0,-1,0)':'y-',
                           '(0,0,1)':'z+',
                           '(0,0,-1)':'z-',
                           '[1,0,0]':'x+',
                           '[-1,0,0]':'x-',
                           '[0,1,0]':'y+',
                           '[0,-1,0]':'y-',
                           '[0,0,1]':'z+',
                           '[0,0,-1]':'z-',                           
                           }

_l_axis_by_string = ('x+','y+','z+','x-','y-','z-') #Used for several menus and what not
_d_short_axis_to_long = {'x':'x+',
                         'y':'y+',
                         'z':'z+'}
_d_axis_to_index = {'x':0, 'y':1, 'z':2}  #bare axis letter -> vector component index
# bare axis letter -> (min, max) indices into mc.exactWorldBoundingBox / bbox lists [xmin,ymin,zmin,xmax,ymax,zmax]
_d_axis_to_bbox_indices = {'x': (0, 3), 'y': (1, 4), 'z': (2, 5)}
# 2d layout plane -> (column axis, row axis)
_d_plane_to_axes = {'xy': ('x', 'y'),
                    'xz': ('x', 'z'),
                    'yx': ('y', 'x'),
                    'yz': ('y', 'z'),
                    'zx': ('z', 'x'),
                    'zy': ('z', 'y')}

d_vectorToString = {
    '(1, 0, 0)' :'x+',
    '(-1, 0, 0)':'x-',
    '(0, 1, 0)' :'y+',
    '(0,-1, 0)':'y-',
    '(0, 0, 1)' :'z+',
    '(0, 0,-1)':'z-'
}

d_tupleToString = {
    '(1, 0, 0)':'x+',
    '(-1, 0, 0)':'x-',
    '(0, 1, 0)':'y+',
    '(0,-1, 0)':'y-',
    '(0, 0, 1)':'z+',
    '(0, 0,-1)':'z-'
}

d_shortAxisToLong = {
    'x':'x+',
    'y':'y+',
    'z':'z+'
}

#>>> Colors
#===================================================================
_d_colors_to_index = {'black':1,'grayDark':2,'grayLight':3,'redDark':4,
                      'blueDark':5,'blueBright':6,'greenDark':7,'violetDark':8,
                      'violetBright':9,'brownReg':10,'brownDark':11,
                      'orangeDark':12,'redBright':13,'greenBright':14,'blueDull':15,
                      'white':16,'yellowBright':17,'blueSky':18,'teal':19,
                      'pink':20,'peach':21,'yellow':22,'greenBlue':23,'tan':24,
                      'olive':25,'greenYellow':26,'greenBlue':27,'blueGray':28,
                      'blueGrayDark':29,'purple':30,'purpleBrown':31,
                      'yellowOrange':32}

_d_colors_to_RGB = {'red':(1,0,0),'redDark':(.6,0,0),'redLight':(1,.2,.2),'redBlack':(.25,0,0),'redWhite':(1,.8,.8),
                    'orange':(1,.27,0),'orangeDark':(.65,.1,0),'orangeLight':(1,.5,.2),'orangeBlack':(.2,.02,0),'orangeWhite':(1,.6,.1),                    
                    'yellow':(1,.7,0),'yellowDark':(.882,.815,.121),'yellowLight':(1,.8,.1),'yellowBlack':(.25,.25,0),'yellowWhite':(1,.9,.5),
                    'yellowOrange':(1,.58,.12),
                    'green':(0,.4,0),'greenDark':(0,.25,0),'greenLight':(.1,.8,.1),'greenBlack':(0,.129,0),'greenWhite':(.667,1,.667),                                        
                    'blue':(0,0,1),'blueDark':(0,.05,.4),'blueLight':(.06,.275,1),'blueBlack':(0,0,.25),'blueWhite':(.634,.79,.98),
                    'purple':(.22,0,.44),'purpleDark':(.22,0,.44),'purpleLight':(.5,0,1),'purpleBlack':(.05,0,.1),'purpleWhite':(.8,.6,1),
                    'teal':(0,1,.5),'blueSky':(.392,.789,1.0),'blueSkyDark':(0.0,.535,1.0),'blueSkyLight':(0.0,.535,1.0),'blueSkyWhite':(0.0,.73,1.0),
                    'pink':(1.0,.305,1.0),'peach':(1.0,.8,.6),
                    'white':(1,1,1),'black':(0,0,0),
                    'gray':(.5,.5,.5),'gray25':(.25,.25,.25),'gray75':(.75,.75,.75),
                    }

_d_colorSetsRGB = {'red':('White','Light','Dark','Black'),
                   'orange':('White','Light','Dark','Black'),
                   'yellow':('White','Light','Dark','Black'),
                   'green':('White','Light','Dark','Black'),
                   'blue':('White','Light','Dark','Black'),
                   'teal':(),
                   'white':(),
                   'black':(),
                   'gray':('25','75')}

_d_colorsByIndexSets = {'red':('pink','redBright','redDark'),
                        'orange':('orangeDark','peach'),
                        'yellow':('yellow','yellowBright'),
                        'blue':('blueBright','blueDark','blueDull','blueGray','blueGrayDark','blueSky','teal'),
                        'green':('greenBlue','greenBright','greenDark','greenYellow','olive'),
                        'purple':('purple','purpleBrown','violetBright','violetDark'),
                        'brown':('brownDark','brownReg','tan','purpleBrown'),
                        'b&w':('black','white','grayDark','grayLight')}


#We have our main dicts which use rgb and a corresponding setup for old stuff...
_d_side_colors = {'left':{'main':'blue',
                          'sub':'blueWhite',
                          'aux':'blueDark',
                          'accent':'teal'},
                  'right':{'main':'red',
                           'sub':'redWhite',
                           'aux':'redDark',
                           'accent':'pink'},
                  'special':{'pupil':'black'},                  
                  'center':{'main':'yellow',
                            'sub':'yellowWhite',
                            'aux':'yellowDark',
                            'accent':'yellowOrange'}}
_d_side_colors_index = {'left':{'main':'blueBright',
                                'sub':'blueSky',
                                'aux':'blueDark',
                                'accent':'teal'},
                        'special':{'pupil':'black'},                  
                        
                        'right':{'main':'redBright',
                                 'sub':'pink',
                                 'aux':'redDark',
                                 'accent':'pink'},
                        'center':{'main':'yellow',
                                  'sub':'yellowBright',
                                  'aux':'peach',
                                  'accent':'yellowOrange'}}

# cgmSettings.conf colorLeft/Right/Center is primary,secondary.
# left/right → main,sub. center conf is yellowBright,peach → sub,aux (main is 'yellow').

#>>> Gui
#===================================================================
_d_gui_state_colors = {'normal':(1,1,1),
                       'ready':( 0.166262 ,0.5 , 0.022797),
                       'keyed':(0.870588, 0.447059, 0.478431),
                       'locked':(0.360784, 0.407843, 0.454902),
                       'connected':(0.945098, 0.945098, 0.647059),
                       'reserved':(0.411765 , 0.411765 , 0.411765),
                       'semiLocked':( 0.89, 0.89, 0.89),
                       'help':(0.8, 0.8, 0.8),
                       'warning':(0.837, 0.399528, 0.01674),
                       'error':(1, 0.0470588, 0.0677366),
                       'black':(0,0,0)}

_d_gui_direction_colors = {'center':(0.971679, 1, 0),
                           'centerSub':(0.972, 1, 0.726),
                           'left':(0.305882 ,0.814528, 1),
                           'right':(0.976471 ,0.355012, 0.310173)}

_d_gui_direction_colors_sub  = {}
for k,l in list(_d_gui_direction_colors.items()):
    _d_gui_direction_colors_sub[k] = [v * .8 for v in l]

_d_gui_direction_colors_dark  = {}
for k,l in list(_d_gui_direction_colors.items()):
    _d_gui_direction_colors_dark[k] = [v * .5 for v in l]
    

#...new method
_d_gui_direction_colors_use = {}

for k,color in list(_d_gui_direction_colors.items()):
    _d = {}
    _d_gui_direction_colors_use[k] = _d
    _d['raw'] = color      
    _d['base'] = [v *.9 for v in color ]
    _d['base2'] = [v *.75 for v in color ]    
    #_d['light'] = [ MATH.Clamp(v*2.0,None,.9) for v in color ]
    _d['bgc'] = [ v * .7 for v in _d['base'] ]
    _d['bgc2'] = [ v * .6 for v in _d['base'] ]    
    _d['button'] = [v *.5 for v in _d['bgc'] ]
    _d['header'] = [v *.4 for v in _d['bgc'] ]



#>>>Object Sets
#==================================================================
objectSetTypes = {'animation':'animSet',
                  'layout':'layoutSet',
                  'modeling':'modelingSet',
                  'td':'tdSet',
                  'fx':'fxSet',
                  'lighting':'lightingSet'}


#>>>Option vars
#=================================================================
l_resetModes = ('all','transforms','keyable')


#>>>Scene trash files
#=================================================================
# Generated / temp files the Scene "File Trash" Query/Clean treats as trash.
# P4 sweeps (unknown files, p4 add) never offer or add these.
# Consumers: cgmPy.os_Utils.find_tmpFiles, lib.perforce.is_scene_trash_file
l_sceneTrashEndMatch = ('_batch.py', '_MRSbatch.py')
# Extensions longer than 3 chars that start with ma/mb are Maya temp/backup files,
# except these real extensions.
l_sceneTrashExtMask = ('max', 'mab', 'markdown', 'mapping')

#>>>Scene rename
#=================================================================
# Characters that bound a whole-name token in a Scene file/folder basename
# (hero_rig_v001.ma -> tokens hero / rig / v001 / ma). Consumer: cgmPy.os_Utils.plan_rename_in_path
str_sceneRenameTokenDelims = '_-.'

#>>>Side tokens
#=================================================================
# Side tokens that trade places when a control is mirrored (L_arm <-> R_arm, left <-> right).
# Built from d_shortNames so the short forms stay in one place. Consumer: animClip_dat Auto mapping.
d_sideTokenSwap = {}
for _l, _r in ((d_shortNames['left'], d_shortNames['right']),
               (d_shortNames['left'].lower(), d_shortNames['right'].lower()),
               ('left', 'right'),
               ('Left', 'Right')):
    d_sideTokenSwap[_l] = _r
    d_sideTokenSwap[_r] = _l
