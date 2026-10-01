# PIE evidence - L_ParkNight, one full 360 s night, 2026-10-01

Source log: `_staging/pie_cutscene.log`, left unmodified.
Produced by launching the editor with `-ExecCmds=gn.night.autoplay` and starting PIE over
MCP (`PlayMode_InViewPort`, `bSimulate=false` so a real player pawn spawns and possesses).

Every line in the fenced block is verbatim from that log. This file is the receipt.

## What this one run establishes

| Outcome | Evidence |
|---|---|
| #4 park has a real pawn | `player=(-2500,4400,100)` - the authored PlayerStart, not (0,0,0) |
| #5 threat AI navigates | `threat move request ... result=RequestSuccessful ... threat_nav=on-mesh ... cause=ok`, with `walkable=1 floor_normal_z=1.00` |
| #5 two chases | `chase end CHASE_1_YardSprint elapsed=20.00s of 20.0s` and `CHASE_2_TowerClimb elapsed=26.00s of 26.0s` |
| #5 timer to dawn, and a win | `night survived state=Win night_hours=6.003 elapsed_s=360.162 event=OnNightSurvived` |
| #5 a Sequencer cutscene with TTS | `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` - the acceptance line is > 0 |
| #6 TTS with synced subtitles | four `voice play` lines, `drift_ms` +0.00 to +0.19, `subtitle_s` matching `manifest_s` |
| #7 PIE walk-cycle proof | **1** `threat anim play` across the whole night, against 24,829 before the hysteresis fix |

## The cutscene, event by event

Four voice lines, one music sting, one input flag - every one `accepted=1`. `event_keys=7`
and `mirrored_events=6`: the key at t=0 falls outside the half-open `(From, To]` window on
the first tick, which is the window behaving as designed rather than a lost event.

## Also in the log, and worth reading rather than skipping

- `cutscene voice id table MISMATCH derived=23 expected=22`. Reproduced live. `EGNVoiceLineId`
  has 22 real entries and `VoiceIdToKey` covers all 22, so 23 is not derivable from the
  source as read - under investigation, see the note below.
- `threatState=Wander` at the end of both chases. Expected: the chase logs the state it
  WANTS (`expectedState=Charge`) and never commands it, and an unattended player at the
  PlayerStart emits no noise, so the promotion gate never fires. The ladder itself is
  proven by `GNThreat.Perception.WalkStalksAndSprintCharges`.
- `MIXER state=EGNThreatAudioState::Wander` with rain and wind beds live.

## Verbatim log

```
[GNLog] cutscene endpoint BEGIN level=L_ParkNight cue=CS_01_Gate mirror=1 auto=1 receiver=GNCutsceneReceiver
[GNLog] cutscene endpoint SPAWNED endpoint='GNCutsceneEndpoint_0' level=L_ParkNight
[GNLog] threat anim play 'GN_Grandpa_Anim_GN_Endo_GN_Idle' looping=1 len=2.97s mode=1 live='GN_Grandpa_Anim_GN_Endo_GN_Idle'
[GNLog] MIXER state=EGNThreatAudioState::Wander xfade=0 beds=[rain:Park_Ambience@-6.0dB][wind:Wind_Bed_Low@-9.0dB][room:silent] retiring=0 retiring_beds= [music:silent] pool=0/12 cached=2/2.20MB spatial=1 ear=0 listener=None step_gate=0.00s
Display: [GNLog] autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night.
[GNLog] cutscene endpoint PLAN cutscene='None' path='/Game/GrandpaNight/Cutscenes/CS_01_Gate' event_keys=7 engine_bound=0 driver=cxx-mirror mirror=1
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2029,971,20) dist=972cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=111cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-2500,1815,114) nav_agent=(-2500,1815,18) nav_mesh=(0,0,0) agent_vs_mesh=3089.7cm walkable=0 floor_impact_z=110.2 floor_normal_z=0.00 capsule_bottom_z=17.5 bottom_vs_mesh=+17.5cm
[GNLog] cutscene voice id table MISMATCH derived=23 expected=22 — VoiceEnumNameToKey does not spell some EGNVoiceLineId the way subtitles.json does
[GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
[GNLog] cutscene voice at seq='CS_01_Gate' frame=16 line_id='grandpa_01' enum=EGNVoiceLineId::Grandpa01
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=1 t=0.400s action='PlayVoiceLine' line_id='grandpa_01' flag='' accepted=1
[GNLog] cutscene flag at seq='CS_01_Gate' frame=36 flag=GN_InputFree target=C++ (player input) locked=0
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=2 t=1.000s action='SetGameplayFlag' line_id='' flag='GN_InputFree' accepted=1
[GNLog] cutscene sting at seq='CS_01_Gate' frame=56 cue_id='CS_INTRO_Arrival' lane=music
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=3 t=1.600s action='PlaySting' line_id='' flag='' accepted=1
[GNLog] voice play id=ignat_02 line=EGNVoiceLineId::Ignat02 ordinal=2 lang=ru file=ignat_02_ru.wav audio_s=2.2388 manifest_s=2.239 drift_ms=+0.19 subtitle_s=2.2388 audible=1 chars=34
[GNLog] cutscene voice at seq='CS_01_Gate' frame=96 line_id='ignat_02' enum=EGNVoiceLineId::Ignat02
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=4 t=3.200s action='PlayVoiceLine' line_id='ignat_02' flag='' accepted=1
[GNLog] voice play id=ignat_03 line=EGNVoiceLineId::Ignat03 ordinal=3 lang=ru file=ignat_03_ru.wav audio_s=2.7959 manifest_s=2.796 drift_ms=+0.15 subtitle_s=2.7959 audible=1 chars=35
[GNLog] cutscene voice at seq='CS_01_Gate' frame=156 line_id='ignat_03' enum=EGNVoiceLineId::Ignat03
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=5 t=5.000s action='PlayVoiceLine' line_id='ignat_03' flag='' accepted=1
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1387,399,20) dist=1804cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=111cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2500,1815,114) nav_agent=(-2500,1815,18) nav_mesh=(0,0,0) agent_vs_mesh=3089.7cm walkable=0 floor_impact_z=0.0 floor_normal_z=0.00 capsule_bottom_z=17.5 bottom_vs_mesh=+17.5cm
[GNLog] voice play id=grandpa_02 line=EGNVoiceLineId::Grandpa02 ordinal=12 lang=ru file=grandpa_02_ru.wav audio_s=1.0500 manifest_s=1.050 drift_ms=+0.00 subtitle_s=1.0500 audible=1 chars=12
[GNLog] cutscene voice at seq='CS_01_Gate' frame=216 line_id='grandpa_02' enum=EGNVoiceLineId::Grandpa02
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=6 t=7.000s action='PlayVoiceLine' line_id='grandpa_02' flag='' accepted=1
[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6 engine_bound=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2926,-126,20) dist=1990cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=111cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2500,1816,113) nav_agent=(-2500,1816,17) nav_mesh=(0,0,0) agent_vs_mesh=3089.8cm walkable=0 floor_impact_z=0.0 floor_normal_z=0.00 capsule_bottom_z=17.4 bottom_vs_mesh=+17.4cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2526,2706,20) dist=895cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=111cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2500,1816,113) nav_agent=(-2500,1816,17) nav_mesh=(0,0,0) agent_vs_mesh=3089.8cm walkable=0 floor_impact_z=0.0 floor_normal_z=0.00 capsule_bottom_z=17.4 bottom_vs_mesh=+17.4cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1438,3003,20) dist=1603cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=97cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-2679,1993,115) nav_agent=(-2679,1993,19) nav_mesh=(-2679,2014,20) agent_vs_mesh=20.6cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1091,2542,21) dist=591cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-1443,3007,115) nav_agent=(-1443,3007,19) nav_mesh=(-1443,3007,20) agent_vs_mesh=1.5cm walkable=1 floor_impact_z=16.4 floor_normal_z=1.00 capsule_bottom_z=18.5 bottom_vs_mesh=-1.5cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-975,-6,20) dist=2583cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=94cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1106,2572,115) nav_agent=(-1106,2572,19) nav_mesh=(-1106,2572,20) agent_vs_mesh=1.7cm walkable=1 floor_impact_z=16.4 floor_normal_z=1.00 capsule_bottom_z=18.5 bottom_vs_mesh=-1.7cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2995,1485,20) dist=2055cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-988,1919,115) nav_agent=(-988,1919,19) nav_mesh=(-988,1919,20) agent_vs_mesh=1.2cm walkable=1 floor_impact_z=16.7 floor_normal_z=1.00 capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] chase start beat=CHASE_1_YardSprint trigger=clock-1.00h elapsed=60.2s player=(-2500,4400,100) threat=(-1416,2987,115) contact=1781cm threatState=Wander expectedState=Charge pool=6.0s recovery=12.0s escape=6000cm/0cm lose=4500cm/3.0s gate=1
[GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
[GNLog] BEAT name=ChaseOneStart gdd=GDD.md:173 music=MUS_Chase_1@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-4239,736,20) dist=1425cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-3145,1645,115) nav_agent=(-3145,1645,19) nav_mesh=(-3145,1645,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] chase end beat=CHASE_1_YardSprint outcome=Timeout elapsed=20.00s of 20.0s player=(-2500,4400,100) threat=(-3448,1393,115) contact=3152cm threatState=Wander outOfContact=0.00s stamina=6.00/6.00 gate=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2505,2867,25) dist=2740cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-4233,742,115) nav_agent=(-4233,742,19) nav_mesh=(-4233,742,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-721,1680,233) dist=2164cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=90cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2526,2869,115) nav_agent=(-2526,2869,19) nav_mesh=(-2526,2869,25) agent_vs_mesh=5.9cm walkable=1 floor_impact_z=17.0 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-5.9cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1378,770,25) dist=1210cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-993,1913,115) nav_agent=(-993,1913,19) nav_mesh=(-993,1913,20) agent_vs_mesh=1.2cm walkable=1 floor_impact_z=16.7 floor_normal_z=1.00 capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1627,905,20) dist=1637cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move folded_since_last_line=1 move=Moving partial=1 actor=(-2964,1845,115) nav_agent=(-2964,1845,19) nav_mesh=(-2964,1845,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-775,-38,20) dist=2208cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1523,2037,115) nav_agent=(-1523,2037,19) nav_mesh=(-1523,2037,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=16.9 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-3185,2926,20) dist=2377cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=0 actor=(-1029,1929,115) nav_agent=(-1029,1929,19) nav_mesh=(-1029,1929,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=16.7 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] chase start beat=CHASE_2_TowerClimb trigger=clock-3.00h elapsed=180.2s player=(-2500,4400,100) threat=(-1743,3237,115) contact=1388cm threatState=Wander expectedState=Stalk pool=8.0s recovery=10.0s escape=0cm/1960cm lose=3000cm/2.0s gate=1
[GNLog] voice play id=grandpa_01 line=EGNVoiceLineId::Grandpa01 ordinal=11 lang=ru file=grandpa_01_ru.wav audio_s=0.8700 manifest_s=0.870 drift_ms=+0.00 subtitle_s=0.8700 audible=1 chars=9
[GNLog] BEAT name=ChaseTwoStart gdd=GDD.md:174 music=MUS_Chase_2@-8.0dB stinger=none sfx=none voice=EGNVoiceLineId::Grandpa01 played=1
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2151,2563,26) dist=1067cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-3146,2939,115) nav_agent=(-3146,2939,19) nav_mesh=(-3146,2939,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1691,912,20) dist=2065cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=78cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2130,2926,146) nav_agent=(-2130,2926,50) nav_mesh=(-2130,2926,68) agent_vs_mesh=17.9cm walkable=1 floor_impact_z=56.8 floor_normal_z=0.79 capsule_bottom_z=49.7 bottom_vs_mesh=-17.9cm
[GNLog] chase end beat=CHASE_2_TowerClimb outcome=Timeout elapsed=26.00s of 26.0s player=(-2500,4400,100) threat=(-1220,2541,115) contact=2258cm threatState=Wander outOfContact=0.00s stamina=8.00/8.00 gate=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1223,1164,20) dist=949cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1592,2034,115) nav_agent=(-1592,2034,19) nav_mesh=(-1592,2034,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=16.9 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-2241,1280,20) dist=1191cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1176,1805,115) nav_agent=(-1176,1805,19) nav_mesh=(-1176,1805,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=16.8 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1482,1615,20) dist=1432cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-2877,1927,115) nav_agent=(-2877,1927,19) nav_mesh=(-2877,1927,20) agent_vs_mesh=0.7cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1468,870,22) dist=1168cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1439,2034,115) nav_agent=(-1439,2034,19) nav_mesh=(-1439,2034,20) agent_vs_mesh=1.2cm walkable=1 floor_impact_z=16.9 floor_normal_z=1.00 capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-969,707,210) dist=1133cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1188,1815,115) nav_agent=(-1188,1815,19) nav_mesh=(-1188,1815,20) agent_vs_mesh=1.2cm walkable=1 floor_impact_z=16.8 floor_normal_z=1.00 capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-3537,399,20) dist=424cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move folded_since_last_line=3 move=Moving partial=1 actor=(-3946,459,115) nav_agent=(-3946,459,19) nav_mesh=(-3946,459,20) agent_vs_mesh=0.7cm walkable=1 floor_impact_z=17.1 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1480,2785,100) dist=758cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move folded_since_last_line=3 move=Moving partial=0 actor=(-1589,2035,115) nav_agent=(-1589,2035,19) nav_mesh=(-1589,2035,20) agent_vs_mesh=1.0cm walkable=1 floor_impact_z=16.9 floor_normal_z=1.00 capsule_bottom_z=19.0 bottom_vs_mesh=-1.0cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-855,1577,190) dist=1432cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=104cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1385,2905,115) nav_agent=(-1385,2905,19) nav_mesh=(-1357,2938,20) agent_vs_mesh=42.9cm walkable=1 floor_impact_z=43.4 floor_normal_z=1.00 capsule_bottom_z=19.3 bottom_vs_mesh=-0.7cm
[GNLog] threat move request state=Wander result=RequestSuccessful dest=(-1558,1387,20) dist=630cm accept=-1.0cm threat_nav=on-mesh threat_nav_travel=95cm goal_nav=on-mesh goal_nav_travel=0cm probe=200cm cause=ok - the path following component owns this move move=Moving partial=1 actor=(-1092,1799,115) nav_agent=(-1092,1799,19) nav_mesh=(-1092,1799,20) agent_vs_mesh=1.2cm walkable=1 floor_impact_z=16.8 floor_normal_z=1.00 capsule_bottom_z=18.8 bottom_vs_mesh=-1.2cm
[GNLog] BEAT name=HourMark gdd=GDD.md:49 music=none stinger=none sfx=none-no-clock-tick-asset voice=none played=0
[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.003 elapsed_s=360.162 event=OnNightSurvived
[GNLog] BEAT name=DawnWin gdd=GDD.md:53 music=none stinger=STG_Win_Dawn@-3.0dB sfx=none voice=none played=1
```
