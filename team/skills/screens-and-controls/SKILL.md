---
name: screens-and-controls
description: Use it when you design, build or check a phone screen, or any screen with a picture, a 3D scene or a game. How controls stay in reach, stay out of the way, and do what the finger meant.
---

# Screens and controls

Much of this was learned on a real phone, on screens whose tests had passed. `team/design-rules.md` holds too:
labels, dialogs, rows, lists and badges are there and not repeated here.

**Before you hand over,** go through the list and answer each check with yes or no. Do it upright and sideways, by touch.

## In reach

1. **Movement controls stand at the bottom, one for each thumb.** The visitor can move them; the place is kept in
   the browser, and one press brings it back.
   *Why:* hands differ, and nobody can hold a phone and reach its middle.
   *Check:* move them, reload, reset. They never leave the screen, also after turning the phone.
2. **What opens closes with an X, always in the same corner,** at least 44 x 44 px, and it stays there while the
   content scrolls. Its accessible name is a word ("Close").
   *Why:* nobody should search for the way out.
   *Check:* scroll to the end of every window: the X is still there, and closes at the first press.
3. **The button to the main action has a word,** not only a sign.
   *Why:* a sign is understood only by those who know it already.
   *Check:* somebody who has never seen the screen says what each button does.

## Out of the way

4. **Controls never cover what the screen is about.** On the picture stays only what is needed now. The rest is
   behind one menu button or an arrow, at most two presses away. The accessibility button stays in view.
   *Why:* five useful buttons together hide the thing they serve.
   *Check:* a test adds up the area under the controls and fails above the budget. First values: 12% on a phone held
   sideways, 16% upright, 10% on a wide screen. No control or label lies on another, or on the person in front.
5. **Joysticks are see-through until they are touched.** Their lines keep a contrast of 3:1 on any background.
   *Check:* look at them over the lightest and the darkest part of the scene.
6. **The screen makes room by itself** when the phone is turned, the browser's bars come and go, or the text grows.
   One rule for all sizes, not a special case for each.
   *Check:* turn the phone in the middle of an action, with a window open. Look at every new layout in wide letters
   too (here `LETTERS="DejaVu Sans"`): other devices have other letters, and a line that just fits breaks there.

## Nothing hidden, nothing wrong

7. **Cut content says that there is more** ("More below"), and says so no longer at the end.
   *Why:* a list that ends neatly at the edge looks finished.
   *Check:* longest and shortest content, in every window.
8. **Every list reaches its last line by finger,** sideways too, and that line is not under a bar.
   *Check:* scroll to the end with a real touch, not with the wheel or a script.
9. **A tap opens the person or thing that was tapped,** never its neighbour. What is drawn on top wins.
   *Check:* a test taps each one in the most crowded place, near its edges too.
10. **Dragging feels natural, and can be inverted.** Everything a drag or a pinch does, a button does too.
    *Check:* one person tries both directions; then do all of it with single taps, and with the keyboard.
11. **A change of language changes everything,** names of people and groups too (rules 12 and 19).
    *Check:* switch, then look for any word left in the other language, also in what is drawn and what is read aloud.
12. **Every option of the accessibility menu is checked** on every screen, and its reset brings everything back
    (rule 20, `team/checklists/accessibility-and-privacy.md`).

## From the start

13. **Numbers and limits are settings,** in one place, with a default and a range: sizes, budgets, times, how many are
    shown.
    *Why:* the first number is a guess, and the operator will want another one.
    *Check:* change each one there and nowhere else: does the screen follow?

What only a real phone can show (thumbs, sunlight, the browser's bars) stays "not checked" until somebody has held
one (rule 16).
