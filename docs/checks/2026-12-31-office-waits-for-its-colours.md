# Release: the office waits for its colours

- Kind: fix
- Reason: in WebKit the whole office was grey until the page was loaded again, when the stylesheet came after the script; seen on the live demo, once in seven first loads
- Tests:

| Role | Commit | Verdict | Date |
|---|---|---|---|

**What changed.** The scene starts when every stylesheet is there and the colours and letters can be read, or after three seconds. What is missing then is asked for once more, and the scene is painted and measured again when it comes. When the colours never come, the line that the office cannot be shown in 3D stands there, with the link to the list.

**Where the fault came from.** The script took a grey for every colour that it could not read, and nothing read them again. With `office.css` held back for 1.5 seconds the versions before (b0de7db, 45c99d4) are grey every time in WebKit, and right in Chromium.

**On Android:** run … on …

**Known:** between three seconds and the arrival of a very late stylesheet the office can still be seen in grey; after that it is right.

**Not checked:** a real iPhone, a real screen reader, real Windows high contrast and the private board from inside (the operator's standing decision of 2026-12-30, 15:21); a real Android phone (2026-12-31, 01:22).
