---
name: pictures-that-move
description: Use it when you design, build or check a picture the visitor moves through or a scene with people in it (3D, a game, a map). How it stays sharp, moves gently, and hides nobody.
---

# Pictures that move

These were found in use and in checks, on screens whose tests had passed. `screens-and-controls`
holds too: the controls are there. **Before you hand over,** answer each check with yes or no.

1. **At rest the picture has every pixel of the screen.** Quality may be lowered only while something moves, and it
   comes back by itself.
   *Why:* writing on a drawn screen was blurred on a real phone, and every emulated phone had shown it well.
   *Check:* a phone with three pixels for one, in the engine of the iPhone: the size of what was drawn, and the
   picture itself at true size, half a second after a movement.
2. **The view moves gently.** Every movement starts and stops softly. A long way, or a large turn, is a fade and not
   a flight. Nothing moves and turns fast at once, nothing turns that the visitor did not ask for, and "stop motion"
   is stronger than all of it.
   *Why:* a view that jumps, races or turns by itself is hard to follow, and can be uncomfortable for people who are sensitive to
   movement (WCAG 2.3.3).
   *Check:* measure place and angle from picture to picture: no change of speed above a limit that is written down.
3. **Nothing flashes more than three times in a second,** also not when a key or a button is held down (WCAG 2.3.1).
   *Why:* it can be dangerous for people with photosensitive epilepsy, and a held key repeats faster than anybody presses.
   *Check:* hold every key and button that turns, jumps or changes the picture, and count the changes in a second.
4. **Whoever is on the team can be found by name on the screen,** working or not: in the scene, or one press away.
   *Why:* people without a name look like people who are missing.
   *Check:* count: the roles that exist, and the names a visitor can reach on a phone. The two numbers are equal.
