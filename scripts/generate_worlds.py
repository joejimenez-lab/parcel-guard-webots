"""One local, reproducible model generates every interactive/evaluation world."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WORLDS = ROOT / 'worlds'
WORLDS.mkdir(exist_ok=True)
config = json.loads((ROOT / 'config/evaluation.json').read_text())

def block(position, size, color, metal=.0, rough=.65):
    xyz = ' '.join(map(str, position)); dimensions = ' '.join(map(str, size))
    return f'Transform {{ translation {xyz} children [ Shape {{ appearance PBRAppearance {{ baseColor {color} metalness {metal} roughness {rough} }} geometry Box {{ size {dimensions} }} }} ] }}'

panels = [((0,0,-.27),(.70,.64,.06)), ((-.33,0,0),(.04,.64,.56)), ((.33,0,0),(.04,.64,.56)), ((0,.30,0),(.70,.04,.56)), ((0,0,.28),(.70,.64,.04))]
body = '\n'.join(block(pos,size,'0.115 0.17 0.23',.15,.55) for pos,size in panels)
collisions = '\n'.join(f'Transform {{ translation {" ".join(map(str,p))} children [ Box {{ size {" ".join(map(str,s))} }} ] }}' for p,s in panels)
feet = '\n'.join(block((x,y,-.38),(.068,.064,.16),'0.09 0.12 0.13',.6) for x in (-.27,.27) for y in (-.25,.25))
sensors = '\n'.join(f'''DistanceSensor {{ translation {x} {y} .245 rotation 0 1 0 1.570796 name "parcel_{ix}_{iy}" type "generic" lookupTable [0 0 .005, .6 .6 .005] }}''' for ix,x in enumerate(config['sensor_coordinates_m']) for iy,y in enumerate(config['sensor_coordinates_m']))
# A generic DistanceSensor points along local +X. The interior floor is
# 0.24 m below the robot origin. These rays cross the cavity left to right.
side_z = round(-.24 + config['side_sensor_height_m'], 4)
side_sensors = '\n'.join(
    f'''DistanceSensor {{ translation {config['side_sensor_x_m']} {y} {side_z} name "side_{i}" type "generic" lookupTable [0 0 .005, .6 .6 .005] }}'''
    for i, y in enumerate(config['sensor_coordinates_m']))
# The trim is visual only. Sensor and joint collision shapes remain separate.
ivory, graphite, alloy = '0.88 0.91 0.92', '0.045 0.088 0.135', '0.51 0.61 0.68'
mint = '0.04 0.85 0.71'
keypad = '\n'.join(block((.216 + i % 3 * .029, -.052, .019 - i // 3 * .029),
                         (.023,.012,.022), mint if i == 11 else ivory, .15, .35) for i in range(12))
trim = [
    block((0,0,.304),(.721,.674,.023),ivory,.17,.45),
    block((0,0,-.296),(.716,.668,.023),graphite),
    block((0,0,-.24),(.608,.556,.006),alloy),
    block((0,0,-.428),(.602,.568,.058),graphite),
]
for sign in (-1, 1):
    trim += [block((sign*.352,-.002,.004),(.01,.59,.538),'0.21 0.30 0.385',.24),
             block((sign*.358,.207,.158),(.005,.087,.009),mint)]
    trim += [block((sign*.358,.231-.019*i,-.171),(.006,.009,.073),graphite)
             for i in range(9)]
for y in config['sensor_coordinates_m']:
    trim.append(block((-.309,y,-.16),(.002,.025,.032),graphite))
    trim.append(block((-.307,y,-.16),(.002,.012,.012),mint))
    for x in config['sensor_coordinates_m']:
        trim.append(block((x,y,.256),(.021,.021,.009),graphite))
exterior = '\n'.join(trim)
face = [
    block((.35,0,0),(.70,.035,.56),graphite,.25,.6),
    block((.35,-.022,-.088),(.672,.012,.351),ivory,.1,.42),
    block((.35,-.022,.176),(.672,.012,.170),graphite,.16,.34),
    block((.35,-.03,.168),(.39,.01,.036),'0.02 0.037 0.05'),
    block((.245,-.037,-.029),(.126,.023,.174),graphite,.25,.4),
    block((.59,-.03,0),(.074,.015,.19),graphite),
    block((.593,-.071,0),(.032,.032,.138),alloy,.7,.23),
    block((.655,-.045,0),(.074,.029,.083),graphite,.24),
    block((.245,-.052,.044),(.069,.006,.005),mint),
]
for z in (-.185,.185):
    face.extend([block((.011,-.027,z),(.029,.035,.094),graphite),
                 block((.011,-.031,z),(.031,.032,.066),alloy,.48)])
for i in range(3):
    face.append(block((.066+.016*i,-.030,.162),(.01,.008,.017+.012*i),mint))
door_skin = '\n'.join(face)
BASE = f'''#VRML_SIM R2025a utf8
WorldInfo {{ basicTimeStep 32 randomSeed 42 title "Parcel Guard | Delivery Security Box" info ["Parcel Guard - dual-view parcel sensing" "One parcel; local simulation and simulated connectivity"] }}
DEF CAMERA Viewpoint {{ orientation -0.186473 0.091566 0.978184 2.246021 position 1.7 -2.2 1.55 fieldOfView .62 }}
Background {{ skyColor [.83 .88 .935] }}
DirectionalLight {{ direction -.4 .5 -1 intensity 1.8 castShadows TRUE color 1 1 1 }}
DirectionalLight {{ direction .5 -.3 -.5 intensity .8 color 1 1 1 }}
Solid {{ translation 0 0 -.04 children [ Shape {{ appearance PBRAppearance {{ baseColor .76 .82 .86 roughness 1 }} geometry Box {{ size 100 100 .08 }} }}  ] boundingObject Box {{ size 100 100 .08 }} }}
DEF BOX Robot {{
 translation 0 0 .46 controller "lockbox_controller" window "lockbox_window"
 children [
  Emitter {{ name "status_tx" channel 2 }} Receiver {{ name "command_rx" channel 1 }}
  Emitter {{ name "scene_tx" channel 3 }} Emitter {{ name "event_tx" channel 4 }}
  Emitter {{ name "security_reply_tx" channel 5 }}
  {sensors}
  {side_sensors}
  {body} {feet} {exterior}
  HingeJoint {{
   jointParameters HingeJointParameters {{ axis 0 0 -1 anchor -.35 -.32 0 minStop -0.02 maxStop 1.40 dampingConstant 0.1 }}
   device [ RotationalMotor {{ name "door_motor" minPosition 0 maxPosition 1.35 maxVelocity 1.5 maxTorque 20 }} PositionSensor {{ name "door_position" }} ]
   endPoint DEF DOOR Solid {{
    translation -.35 -.32 0
    children [
     Accelerometer {{ name "door_accel" translation .35 0 0 }}
     {door_skin}
     LED {{ name "status_led" translation .35 -.037 .168 color [] gradual TRUE children [Shape {{ appearance PBRAppearance {{ baseColor 0 0 0 emissiveColor 0 0 0 roughness .4 }} geometry Box {{ size .36 .008 .012 }} }}] }}
     {keypad}
     SliderJoint {{
      jointParameters JointParameters {{axis 1 0 0 position .08 minStop -.01 maxStop .09 dampingConstant 1}}
      device [ LinearMotor {{name "latch_motor" minPosition 0 maxPosition .08 maxVelocity .16 maxForce 50}} PositionSensor {{name "latch_position"}} Brake {{name "latch_brake"}} ]
      endPoint DEF BOLT Solid {{translation .59 -.045 0 children [Shape {{appearance PBRAppearance {{baseColor 1 .59 .06 metalness .28 roughness .25}} geometry Box {{size .12 .05 .045}}}}] name "bolt" boundingObject Box {{size .12 .05 .045}} physics Physics {{density -1 mass .1}}}}
     }}
    ]
    name "door" boundingObject Transform {{ translation .35 0 0 children [Box {{ size .70 .035 .56 }}] }} physics Physics {{density -1 mass 1}}
   }}
  }}
 ]
 name "Parcel Guard" boundingObject Group {{ children [{collisions}] }}
}}
DEF PARCEL Solid {{
 translation 1.05 -.35 .1
 children [
  Shape {{appearance PBRAppearance {{baseColor .65 .43 .23 roughness .85}} geometry Box {{size .28 .22 .20}}}}
  {block((0,0,.101),(.035,.222,.002),'0.84 0.72 0.49')}
  {block((0,-.111,0),(.035,.002,.2),'0.84 0.72 0.49')}
  {block((.07,-.113,.045),(.09,.002,.052),'0.94 0.93 0.84')}
 ]
 name "parcel" boundingObject Box {{size .28 .22 .20}}
}}
DEF FIXTURE Robot {{supervisor TRUE controller "scene_supervisor" children [Receiver {{name "scene_rx" channel 3}} Receiver {{name "event_rx" channel 4}} Emitter {{name "fixture_tx" channel 1}}] name "Independent scene fixture and simulated alert endpoint"}}
'''
RUNNER = '''DEF TEST_RUNNER Robot {supervisor TRUE controller "__CONTROLLER__" children [Emitter {name "command_tx" channel 1} Receiver {name "status_rx" channel 2}] name "Reproducible scenario runner"}
'''
(WORLDS/'delivery_box.wbt').write_text(BASE)
for suffix,controller in [('tests','trial_runner'),('edge_cases','edge_runner'),('sensor_trials','sensor_runner'),('classification','classification_runner'),('benchmark','cycle_runner'),('demo_video','demo_runner'),('resilience_video','resilience_demo'),('progress2','progress2_runner'),('alert_recovery','alert_recovery_runner')]:
    (WORLDS/f'delivery_box_{suffix}.wbt').write_text(BASE+RUNNER.replace('__CONTROLLER__',controller))
SECURITY_RUNNER = RUNNER.replace('__CONTROLLER__', 'security_runner').replace('Receiver {name "status_rx" channel 2}', 'Receiver {name "status_rx" channel 2} Receiver {name "security_rx" channel 5}')
(WORLDS/'delivery_box_security.wbt').write_text(BASE + SECURITY_RUNNER)
(WORLDS/'delivery_box_managed.wbt').write_text(BASE + SECURITY_RUNNER.replace('security_runner', 'managed_runner'))
print('Generated 12 worlds from config/evaluation.json')
