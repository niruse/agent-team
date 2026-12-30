# Checks on Android

Two levels. The first is built and **off**. The second is only described.

| Level | What | Where | State |
|---|---|---|---|
| 1 | A real Chrome on an Android emulator | GitHub's free machines, `.github/workflows/android.yml` | Built, off unless asked for; no run has passed yet |
| 2 | A real Android phone on a USB cable | The operator's computer | Described below; nothing is built or installed |

An emulator is a program that behaves like a phone. It is not a phone: a report says "Android emulator", never "checked on
Android" alone, and the list for a real phone stays "not checked" (rule 16) until somebody walks it.

## The switch, and the operator's yes

Both are needed. Without either of them nothing is downloaded.

1. **The operator accepts the terms.** The emulator and Android come from Google under the Android SDK licence
   (https://developer.android.com/studio/terms). That is a contract, so only the operator accepts it (`team/rules.md`).
   The yes is written here and in `ACCEPTED` in `tests/android/machine.env`, a test keeps the two equal, and no agent fills it in
   without the operator's own yes in their own chat:

   | The operator's yes | To what | For what |
   |---|---|---|
   | 2026-12-30 | Android SDK licence: one agreement in two texts, on Google's page 2026-04-28 and with the packages 2019-01-16; and Google's terms for Chrome | Only checking this project's own website in Chrome, on an emulator, on GitHub's machines that are deleted after each run |

   A second yes, 2026-12-30, to what it sends out: while Android starts, it sends Google the address of GitHub's machine and made-up
   device numbers, nothing of the operator's and no account. Then its network is cut, and the run stops when it is not. In the
   toolbox (rule 22) that is the entry `android-emulator approved 2026-12-30 for T-054`.

   A third yes, 2026-12-30 at 18:45, in every run of these checks: the emulator program may ask Google whether there is a newer version of it
   (below, "with which rights").

   Any other use, another package or another licence is a new question.

2. **The switch is on**, in one of two ways:
   - for one branch: its name begins with `test/android`, for example `test/android-1`. No setting is needed. Any other
     `test/...` branch does not start it;
   - for every `test/...` branch: the repository variable `ANDROID_CHECKS` is `on` (on GitHub: Settings > Secrets and variables >
     Actions > Variables). That is a setting of the repository, so it is the operator's.

   `off` in that variable stops both ways. By hand (Actions > Android > Run workflow) the same two hold.

**When the terms change, the operator is asked again.** Every run first reads the date on Google's page and the text that
comes with the packages (`tests/android/terms.py`). When either is different the run stops, `ACCEPTED` is emptied, and the
new text goes to the legal advisor and then to the operator. Only the licence `android-sdk-license` is meant: the preview releases have another one.

What the use is held to: no Google account; made-up data only; the emulator is told to send no usage statistics; Chrome sends no usage statistics, except in starts
that look for the cause of the crash, and those run only after the network is proved off; as soon as Android has started its network is switched off; nothing of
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
  descriptions do not say which programs are in them; the first run found Chrome there. A run stops at once when there is none.
- **Chrome's start.** This Android is not a developer's build, so Chrome reads our flags only while it is the "debug app" and debugging
  is on (Chromium's own `CommandLineInitUtil.java`). Without them its first-run screen opens, and while that is open it does not open
  its DevTools. The run sets both, reads them back, and then waits up to four minutes for the DevTools. Before
  each start Chrome is set back to its first day.
- **A slow program is waited for.** Android asks whether to close a program that does not answer for some seconds; with its error
  dialogs hidden it does not ask but closes it. So they are not hidden, the run waits until the phone is less busy before it starts
  Chrome, and it answers that question with "Wait", and says so in the log.
- **Chrome crashes, cause not known yet.** See "The crash in the third run".
- **When it fails** the log says what the phone was doing: the versions, the screen in front, the open DevTools sockets, the network, whether our flags could
  be read, whether Chrome still runs, its memory, Android's own record of why its processes ended, the last lines about Chrome, and the last crash once, 14 frames of it. No picture and no list of anything else.
- **The touches** go through Android itself (`adb shell input`), as from a finger, and the page is asked where each one came down.
  Only two thumbs at once begin inside the browser, because `adb` has one finger. The page is read with the Chrome
  DevTools protocol. Playwright can drive Android too, but its makers call that experimental and its touches begin inside the browser.
- **The journeys** (`tests/android/journeys.py`), 17 in all: the list to its end, the office and the back button; a card from above; walking
  by tap; both joysticks, alone and together; sideways; every option of the accessibility menu once, and reset; the CEO's list to
  its end; a sheet scrolled by a finger and closed by a touch outside; the back button closes a sheet first; coming back
  from another app. Both languages where the text matters.

**Time, an estimate:** 10 to 20 minutes. Measured in the first run (2026-12-30), which failed before the first journey: a minute and a half for
downloading, unpacking and starting Android. The journeys themselves, which draw in 3D without a graphics chip, are not measured yet.

### The crash in the third run

2026-12-30, Chrome 133.0.6943.137: its main process ended with a segmentation fault about three seconds after its start and one second after
its graphics process began, twice, at the same place in its own code, with all of our flags and with few of them. No dialog, no
"does not answer" and no lack of memory was in the log, so what was thought after the second run (hidden dialogs) was wrong.

| Candidate | For and against | Asked by |
|---|---|---|
| Drawing through Vulkan, which here a program does | For: the moment; just before, Chrome had set Vulkan up and closed it again; Google's own help for the emulator names Chrome with Vulkan. Against: the crash is not in the graphics process | Without Vulkan; drawing inside the main process |
| One of the flags that were in both sets | Possible | Without `--metrics-recording-only`; without `--disable-breakpad`; only `--disable-fre`; no flags |
| Being the "debug app" | Unlikely | No flags, and not the debug app |
| No network at all | Unlikely: Chrome runs on phones in flight mode every day. It is what remains when every start crashes | **Not asked.** The network stays off; switching it on is a new question to the operator |
| Too little memory | Unlikely: 4 GB, and Android ended nothing for it | The line "memory" in the log |

So `LADDER` in `tests/android/adb.py` starts Chrome in one way after the other, each a change of one thing, until one lives for 20 seconds and
opens its DevTools. The log has one line for each: what was tried, whether it lived, the first line of the crash. The journeys go
on with the way that worked. A start without the flags that keep Chrome's statistics and crash reports off is only to find the cause:
the journeys never use it, it happens on an empty page, and only while the network is proved off ("with which rights", below); without that proof it is left out. "No flags" opens Chrome's
first-run screen, so living there proves less than living with `--disable-fre`. When the cause is known the ladder goes.

### What runs, and with which rights

For the vulnerability researcher (rules 9 and 22) and the security defender. Exact names and checksums: `tests/android/machine.env`.

| What | From where | Runs as |
|---|---|---|
| Three texts, read first: the terms and two indexes | `developer.android.com`, `dl.google.com` | Read by our own `terms.py`; nothing of them runs |
| The emulator, 333 MB | `dl.google.com`, compared with our size and SHA-256 before it is unpacked, over https only | A program on GitHub's machine, as that machine's ordinary user, who may use `sudo` there |
| Android with Chrome, 1.8 GB | the same | Inside the emulator, behind the processor's virtualization |
| `adb`, and the platform files | Already on GitHub's machine; their version is GitHub's choice | The ordinary user |
| Our code, and the Python packages of `requirements-dev.lock` | This repository; PyPI, by hash | The ordinary user |

- `sudo` is used for one thing: a rule that lets that user use `/dev/kvm`, in GitHub's own words. The script that downloads has none.
- The job has no secret. Its token may only read this public repository, and is not left in the working folder.
- While Android starts, it and Google's apps in it speak to Google, as on any new phone (the operator's second yes, above). At the end of
  `emulator.sh`, as soon as Android has started, its network is switched off; our page reaches it through `adb`. Before the first page the run looks whether that is so: Android has to say that it has no
  network, and a request to an outside address has to fail. Otherwise it stops.
- **The proof without Chrome** (`tests/android/alone.py`). Right before the network goes off, `nc` in the phone's own shell has to reach a small listener of
  ours on GitHub's machine through the emulator's network (10.0.2.2; nothing leaves the machine): that is the control. After it the same connection has to fail
  while the listener still answers the machine itself, `ip route get` for an outside address has to say that there is no way, and Android has to say "none". That is asked before
  the first start, again right before each start that leaves out flags against statistics, and once after the last of them; any other answer, an unclear one too, stops the
  run. When the control does not succeed (no `nc`, for example) those starts are left out, and the log says so.
- **The image is from August 2025 and lacks every security fix since.** So it opens our own pages and never another site: the journeys refuse any
  address but this machine's own, and after each one they look where the browser has been. A test keeps it so.
- The emulator program itself, outside the phone, may ask Google whether there is a newer version of it: with the machine's address, its own version and a
  number made up for that machine. Google documents no way to switch that off (the operator's third yes, above).
- Everything ends with the machine, after 45 minutes at the latest.
- The scan for private data allows two more hosts, `dl.google.com` and `developer.android.com`: both are public addresses of Google
  that stand in this document and in `terms.py`. No others were added.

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
