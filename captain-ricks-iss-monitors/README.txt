CAPTAIN RICK'S INTERNATIONAL SPACE STATION MONITORS
A bank of live monitors for the space station, by AARPOTECH.

WHAT SHE IS
-----------
Five monitors that watch the International Space Station with
real, live, free data — no keys, nothing paid, nothing stored up
and dressed as live. She is small on purpose: under a megabyte,
because she is links, not stored data. The heavy things — NASA's
video, the map tiles, the live numbers — come over the wire when
she runs and are never packed aboard.

THE MONITORS
------------
* LIVE POSITION — the station's position read live from the free
  wheretheiss.at service every 10 seconds while the window is
  open: latitude, longitude, altitude, velocity, footprint,
  daylight or eclipse, and the distance from home (Holt/Lansing,
  Michigan). Plotted on a live map with her ground track and the
  footprint she can see. Cross-checked on her own face against
  this program's own orbital math, run on CelesTrak's free
  two-line elements — the gap between the two is printed, plain.
* LIVE FEED — NASA's own live video from the station, through
  NASA's official links only, in Captain Rick's Player (the house
  player frame): the HD Earth Views stream and the Station Video
  stream, with their sound, plus the gathered doors out to
  NASA Live, NASA+, NASA's station page, and Spot the Station.
* CREW ABOARD — who is on the station right now, read live over
  HTTPS from Launch Library's ISS expedition roster, names exactly
  as the source reports them. If that roster can't be reached, a
  second HTTPS crew list is tried. If neither answers, or the
  fallback list is too old to print as live, the screen says so,
  stamps the attempt time, and prints no names.
* PASSES OVER HOME — the station's coming passes over home,
  computed by this program from CelesTrak's elements with real
  orbital math (an SGP4 propagator written for this program):
  rise, peak, and set times in America/Detroit for every pass
  peaking at 10 degrees or better in the next 72 hours.
* UPDATES — the house update shelf: what has applied, and when.
* ABOUT — what she is, where her numbers come from, the labels.

THE BUTTON FORM
---------------
She also takes the button form: a named button on the Captain's
toolbar in the Essence Browser. One tap opens the FULL DISPLAY —
the station's live view looking over at Earth, full screen, in
our player. That is the whole add-on; the suite lives here in the
standalone program. See addon/ADDON-README.txt.

HONEST LABELS — THE HOUSE RULE
------------------------------
What is LIVE is labeled live, what is COMPUTED is labeled
computed, and what is a DOOR out to NASA is labeled a door. If a
source can't be reached, the screen says so and prints nothing —
she never guesses. NASA's feed: our player is the frame; the
picture and its sound are NASA's, straight from NASA's official
stream. We never re-stream, and a recording is never dressed as
live. A black picture is usually Earth's night side; a blue one
is a signal handover; NASA captions their recorded stand-in
"Previously Recorded" — read the corner of the picture.

SOUND AND CONTROLLERS
---------------------
Sound for everything, behind the SOUND switch: clicks on the
buttons, a blip on new data, and the feed's own sound in the
picture. The first tap wakes the speaker (the browsers' rule).
Controllers: touch on a phone, a connected mouse on a desk
machine — accepted the standard way, as a controller; nothing
extra is built in for either. Her drivers are named in
DRIVERS.txt — every one, with its official channel, held by link
in the fleet's driver link library.

RUNNING HER
-----------
Panel (her face): open iss-monitors-panel.html in any browser,
or run the core's server and open http://127.0.0.1:8744/ —
  python3 captain_ricks_iss_monitors.py serve
Core report on the command line:
  python3 captain_ricks_iss_monitors.py          (live report)
  python3 captain_ricks_iss_monitors.py passes   (passes over home)
  python3 captain_ricks_iss_monitors.py selftest (bench self-test)
Install: python3 install.py [folder] — every file checksum-
verified. Uninstall: python3 uninstall.py — removes exactly the
install record's list.

TERMS
-----
Price: $0.99. Under the AARPOTECH Attribution License (LICENSE.txt).
Updates are FREE and AUTOMATIC — the update-package system
(updater.py): packages are checked, checksum-verified, and
applied on their own; a tampered package is refused whole.

HOME GROUND
-----------
Distances and passes are counted from home: Holt/Lansing,
Michigan (42.6915, -84.5484) — the Captain's ground, as shipped.

A free cookie rides in every package from this house — the Captain's gift, an open invitation. It is offered, never forced: ACCEPT ALL COOKIES takes it, REJECT ALL COOKIES leaves it. See COOKIE-CONSENT.txt.

----------------------------------------------------------------
FINE PRINT
----------------------------------------------------------------
        ******************************************
        *      AARPOTECH · SEAL OF INTEGRITY      *
        ******************************************
        True words in the papers. Honest counts
        on the bench. Nothing forced on anybody.

Everything we sell is a program that we package.

FCC NOTICE — RECEIVE-ONLY SOFTWARE. This program is software only. It contains no radio transmitter and no radio receiver, it emits no radio-frequency energy, and it is not a radio frequency device under 47 CFR 2.801 or 47 CFR Part 15; no FCC equipment authorization is required for this software, none is held for it, and AARPOTECH claims no FCC certification, approval, or endorsement for it. The program reads data published for the public (such as USGS and NASA feeds) and plays, by link, the streams that licensed stations publish for the public, over your own device's internet connection; the stations — not this program — hold the FCC licenses for their transmissions. Any radio hardware you use with this program (your telephone, or a receiver or antenna you supply) is the equipment of its own manufacturer, which is responsible for that hardware's compliance with Part 15 of the FCC Rules; the maker of this software is not the manufacturer of your hardware. Operation of any radio frequency device is subject to the condition that it must not cause harmful interference (47 CFR 15.5). This software is not designed or marketed to receive cellular telephone frequencies, and it must not be used to intercept private communications (47 CFR 15.9 and 15.121; 18 U.S.C. 2511; 47 U.S.C. 605).


THE CAPTAIN'S COMPILED NOTES
----------------------------
The Captain's own notes for this build — compiled and edited
from the note papers in this folder — stand in COMPILED-NOTES.txt,
distributed with her papers under the house Notes Law
(December 23, 2026).

=====================================================================
TESTERS WANTED — CAPTAIN RICK'S ISS MONITORS
=====================================================================
The Captain is asking for testers, and for design help, to bring
her up to par.

What to test: the POSITION, FEED, CREW, and PASSES windows; the pass predictions over your own town; and the load meters — on phone and computer.

How to report: open an Issue on her GitHub repo and say what you
pressed, what happened, and your device and browser. Design help
is welcome by the same road.

THE CAPTAIN'S PROMISE: testers and design helpers whose work lands
in the build will be mentioned in the final build for their
attributes — your name in her credits, for what you gave.

