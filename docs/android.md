# Checks on Android

Two levels. The first is built and **off**. The second is only described.

| Level | What | Where | State |
|---|---|---|---|
| 1 | A real Chrome on an Android emulator | GitHub's free machines, `.github/workflows/android.yml` | Built, switched off, never run yet |
| 2 | A real Android phone on a USB cable | The operator's computer | Described below; nothing is built or installed |

An emulator is a program that behaves like a phone. It is not a phone: a report says "Android emulator", never "checked on
Android" alone, and the list for a real phone stays "not checked" (rule 16) until somebody walks it.

## The switch, and the operator's yes

Both are needed. Without either of them nothing is downloaded.

1. **The operator accepts the terms.** The emulator and Android come from Google under the Android SDK licence
   (https://developer.android.com/studio/terms). That is a contract, so only the operator accepts it (`team/rules.md`).
   The yes is written here and in `ACCEPTED` in `tests/android/machine.env`, a test keeps the two equal, and no agent fills it in
   without the operator's own yes in their own chat:

   | The operator's yes | To which text | For what |
   |---|---|---|
   | not given yet | the text of 2026-04-28 | Checking this project's own website in Chrome, on an emulator, on GitHub's machines that are deleted after each run |

2. **The switch is on:** the repository variable `ANDROID_CHECKS` is `on` (on GitHub: Settings > Secrets and variables > Actions >
   Variables). Anything else is off. To go back: `off`, or delete it.

**When the terms change, the operator is asked again.** Every run first reads the date on Google's page and the text that
comes with the packages (`tests/android/terms.py`). When either is different the run stops, `ACCEPTED` is emptied, and the
new text goes to the legal advisor and then to the operator. Only the licence `android-sdk-license` is meant: the preview releases have another one.

What the use is held to: no Google account; made-up data only; the emulator and Chrome send no usage statistics; nothing of
the SDK in this repository, in GitHub's cache or among uploaded files; no picture of the screen is kept.

## Level 1: how it runs

A push to `test/...`, or by hand once the file is on `main`. It is a workflow of its own, beside the main run, so a slow
emulator holds up nothing. **It is not part of the release gate:** the gate does not ask about it, and the mobile tester
writes in the report what it showed. When it is on, its one machine and the 17 of the main run are together below the 20
that a free account may use at once.

- **The machine** is described in one place, `tests/android/machine.env`: the emulator, the Android version, the browser,
  their checksums and the terms. To take another Android, change it there; a package under another licence is a new question to
  the operator.
- **Why the Android with the Play mark:** Google's own guidance is to choose such an image when Chrome is needed. The packages' own
  descriptions do not say which programs are in them, so the first run is what proves it: it stops at once when there is no Chrome.
- **The touches** go through Android itself (`adb shell input`), as from a finger, and the page is asked where each one came down.
  Only two thumbs at once begin inside the browser, because `adb` has one finger. The page is read with the Chrome
  DevTools protocol. Playwright can drive Android too, but its makers call that experimental and its touches begin inside the browser.
- **The journeys** (`tests/android/journeys.py`), 17 in all: the list to its end, the office and the back button; a card from above; walking
  by tap; both joysticks, alone and together; sideways; every option of the accessibility menu once, and reset; the CEO's list to
  its end; a sheet scrolled by a finger and closed by a touch outside; the back button closes a sheet first; coming back
  from another app. Both languages where the text matters.

**Time, an estimate:** 12 to 20 minutes, most of it downloading (2.2 GB), starting Android, and drawing in 3D without a
graphics chip. Replace it with the first run's own numbers.

### What it does not show

- A finger's size and shape, a real screen's brightness, vibration, heat, battery, speed.
- A real graphics chip: here a program draws the 3D scene.
- What makers change: Samsung's and others' own browsers, gestures, large system text, dark modes.
- A screen reader (TalkBack).
- The newest Chrome. The one in the package is fixed; the first lines of the run say which it is.
- An iPhone.

### To change a journey without an emulator

    ANDROID_CHECKS=on ANDROID_STAND_IN=<path of a Chromium> python -m pytest tests/android/journeys.py

A desktop Chromium of a phone's size takes the phone's place. Two journeys fail there and have to: the one that asks whether this is
Android, and the one that goes to another app. It says nothing about Android. `tests/test_android.py` runs with all the
other tests, without a phone: the terms, the switch, the workflow's shape, and the code that speaks to `adb` and to the browser.

## Level 2: a real phone on a cable (not built)

A part of the `mobile-tester`'s work that needs the operator's computer, so it is off until `COMPUTER_ROLES` names that role
(rule 21), and installing anything on that computer waits for the operator's own yes each time.

- **What it would take:** an Android phone with "USB debugging" switched on in its developer options, a cable, and the
  program `adb` on the computer. `adb` is a part of the same SDK, under the same terms. On Windows the phone may need its maker's USB
  driver. No emulator, so the computer's virtualization does not matter.
- **What it would run:** the same journeys. They ask `adb` for the phone, whichever it is.
- **What to know before a yes:** the phone would run with the operator's own Chrome, its open pages and its account. The journeys
  close Chrome, start it anew and clear its cookies. So this level needs a phone or a user profile kept for tests, and changes to the
  code that make sure of it, before it is ever switched on.
- **What it would add** to level 1: a real screen, a real graphics chip and its speed, the maker's own changes, and today's Chrome.
