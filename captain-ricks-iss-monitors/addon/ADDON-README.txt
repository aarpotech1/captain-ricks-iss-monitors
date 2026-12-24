CAPTAIN RICK'S ISS MONITORS — THE TOOLBAR BUTTON (ESSENCE BROWSER ADD-ON)
=========================================================================
By AARPOTECH. Under the AARPOTECH Attribution License (../LICENSE.txt).

WHAT THIS IS — THE CAPTAIN'S DESIGN, EXACTLY
--------------------------------------------
The button is a straight road: one tap on the Captain's toolbar and
it opens the FULL DISPLAY — the station's live view looking over at
Earth, full screen, in Captain Rick's Player. And that's all you
get. No menus to walk, no pile of extras — the view itself.

The full monitor suite (position, feed, crew, passes, updates)
lives in the standalone program. The button is the view.

WHAT RIDES IN THIS FOLDER
-------------------------
  iss-display.html                    the full-screen display
  captain-rick-in-the-chair-small.jpg the Captain's little picture,
                                      on the player's bar

Open iss-display.html and press play: NASA's official live
High-Definition Views stream starts inside our player frame,
full screen. The video itself is NASA's, straight from NASA's own
stream — our player is the frame; nothing is re-streamed, nothing
is stored. It starts muted, the way browsers require; the stream's
own sound controls ride in the picture.

ADDING HER TO THE ESSENCE BROWSER — THE OWNER'S OWN HAND
--------------------------------------------------------
The Essence Browser carries its add-ons as named buttons on its
toolbar — a button carries a name and the door it opens. To add
this one, the owner pastes this button in with the others, with
data-open pointed at wherever the owner keeps this folder:

<button class="tile" data-open="iss-display.html" data-name="ISS Live View"><span class="ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z"/><path d="M2 12h20"/></svg></span><span class="nm">ISS Live View</span></button>

That is the whole install: one button, added by choice, removed by
deleting the button. Nothing installs itself.

TERMS
-----
The ISS Monitors are $0.99. The button form rides with the program;
it is not a second purchase. Updates are free and automatic.
