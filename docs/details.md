# Details

Clumsy Ninja for Android went offline-only in 2018. Its sign-in fails and its cloud save does nothing, so the
progress lives only on the phone. On a current phone the game has more problems. This page covers each.

Everything here is for build 1.33.5 of `com.naturalmotion.clumsyninja` on a 64-bit ARM phone, with your own copy of
the game. A patched copy needs Android 8 or later.

## The storage permission screen never goes away

At its first start the game asks for the storage permission until it gets it. Android 13 and later never grant that
permission, so a new install stops at this screen.

Every patched copy starts without the question. The game keeps its data file and its save in its own folders, which need
no permission. The patch tells the game that it has the permission, and removes the permission from the manifest.

A photo that you save from the game goes to `DCIM/Camera`. Android 11 and later allow that without a permission. On
Android 8 to 10 the photo stays in the photo book of the game and does not reach the gallery.

The Google Play copy still asks. Grant it the permission over adb, and again after every reinstall:

```sh
adb shell pm grant --user 0 com.naturalmotion.clumsyninja android.permission.READ_EXTERNAL_STORAGE
adb shell pm grant --user 0 com.naturalmotion.clumsyninja android.permission.WRITE_EXTERNAL_STORAGE
```

## A touch lands above the finger

The game draws for the whole display. On a phone with a camera cutout, Android keeps a full-screen window below the
cutout. So the picture is squeezed into the smaller window, and the touch position is not. The error grows towards
the bottom of the screen.

On a Galaxy S24 Ultra the picture is 3120 pixels high and the window was 2991. A touch near the bottom landed 124
pixels above the finger.

Every patched copy has the fix: the game window covers the cutout, so the picture and the touch match. The patch adds
one small class as `classes2.dex` and names it as the application class in the manifest. The class sets the cutout
mode of the game window to `shortEdges`. Its source is in `src/`.

Checked on that phone with Android 17: the window is 3120 pixels high and the picture is shown at its own size.
`clumsy-ninja-patch base.apk patched.apk` with no option makes a copy that has only the touch fixes: this one and the
next.

## A drag moves the camera in jumps

The game ignores a finger move that is shorter than 2% of the screen, measured from the last move it took. That is 29
pixels across and 62 pixels up and down on a 1440x3120 display. So the camera follows a drag in jumps, most visibly up
and down. At 120 frames per second, a steady drag moved the camera on every eighth or ninth frame.

Every patched copy keeps the check for the first move of a touch, where it tells a drag from a tap. After that it takes
every move. The camera then moves on every frame of a drag, and grabbing the ninja follows the finger the same way.

## Every return to the game shows a loading screen

When you come back from the home screen or another app, the game keeps its graphics and sound in memory. It still shows
a loading screen for a few seconds. Behind it, the game moves the ninja into a new activity, such as sleep or yoga, and
runs the time you were away.

Every patched copy skips that step after a break of less than 30 minutes. The ninja goes on with what he was doing, and
an open store or window stays open. The quest pause timer and the XP boost icon come back as before. After 30 minutes or
more, the game shows the loading screen and a new activity as before.

## The screen turns off, or dark mode restarts the game

The game can keep the screen on, but nothing in it ever asks for that. Every patched copy keeps the screen on while the
game is open. Close the game when you stop playing, or it uses the battery until you do.

Android also starts the game's activity again when dark mode changes or a Bluetooth keyboard connects. The manifest of a
patched copy tells Android that the game goes on through these changes.

On a Galaxy S24 Ultra with Android 17 the screen stays on. The change for dark mode and keyboards is not tested on a
phone yet.

## The game takes a minute to start

Measured on a Galaxy S24 Ultra with Android 17 and Battery Saver on, from a tap on the icon to the game: a copy made
with `--fps 120` took 57 seconds, and a copy at 30 frames per second took 7.

The engine draws each frame inside a lock on the graphics device. It sleeps outside that lock only to keep the frame
limit. The loading thread needs the same lock for each texture it sends to the graphics chip. Above 30 frames per
second, the loading screen holds the lock nearly all the time, and the loading thread waits.

Before the first frame, the engine waits for Android. Each time the window is not ready, it sleeps half a second.
While the game is paused, it leaves its event loop only after a full second with no events. Together that gave about 3
seconds of black at each start. A return from another app froze the last frame, then showed a second of black.

Every patched copy draws the loading screen at 30 frames per second, as the game shipped; play keeps the higher rate.
The engine also wakes up when the next event arrives, not after a fixed wait. A start now takes about 3 seconds on the
same phone: half a second of black, then the logo and the loading bar. A return from another app shows the game at
once. Most of the rest is the game unpacking its data.

## The game runs at 30 frames per second

The engine steps at a fixed rate, whatever the display can do. `FrameManager::s_mode` in `libClumsyNinja.so` selects
it, and the game ships with the slowest value:

| Mode | Step                | Frame limit |
|------|---------------------|-------------|
| 2    | fixed 30 Hz         | 30          |
| 1    | fixed 60 Hz         | 60          |
| 0    | the real frame time | 60          |

Nothing in the library writes the mode after start-up, so `clumsy-ninja-patch` changes its initial value in your copy
of the package. `--fps 60` selects mode 1. `--fps 120` selects mode 0 and raises the frame limit to 120.

```sh
adb shell pm path --user 0 com.naturalmotion.clumsyninja   # prints package:/data/app/…/base.apk
adb pull /data/app/…/base.apk
adb pull /sdcard/Android/obb/com.naturalmotion.clumsyninja obb
clumsy-ninja-patch base.apk patched.apk --fps 60 --free-store
```

The tool needs Python 3, a JDK (`keytool`) and the Android build-tools (`zipalign`, `apksigner`) on `PATH` or under
`ANDROID_HOME`. It checks the library's hash first and refuses any other build. It signs the result with a key of its
own, kept in `~/.local/share/clumsy-ninja-patch/key.jks`. Keep that file: a later copy must carry the same signature.

Measured on a Galaxy S24 Ultra with Android 17 and a 120 Hz display: 30 frames per second before the patch, 118 with
`--fps 120`.

> [!WARNING]
> Mode 0 ties the physics to the real frame time, and the game never shipped with it. Long play at 120 is not tested
> yet. `--fps 60` is not measured on a device.

The menus stay at 30 frames per second. Each menu is a Scaleform movie with its own frame rate in the data file. Its
tweens run on time, so a higher rate makes them smoother. But most menus also hold timeline animations, which advance
one step per frame: at 120 they would run four times too fast.

## The store refuses every purchase

The game went offline in 2018, and Google Play no longer sells its purchases. Each one ends in "In-App Purchases are
currently disabled on your device".

`--free-store` grants the purchase instead, with the game's own code for a completed purchase: the gems, coins or items
arrive, and the game shows "Purchase successful". Checked on the phone: a gem pack and a coin pack in a row, and both
amounts were still there after a restart. A pack bought from the "You need more gems!" window of an outfit works the
same way.

## The ninja's name cannot be changed

The game has an editor for the ninja's name, but its title bar and its button stay above the top edge of the screen.
No screen shows the name: the belt screen says "You".

`--name-editor` lets the title bar in and shows the name under the level bar and on the belt screen. The option needs
the data file of the game, which the commands above copy into `obb`:

```sh
clumsy-ninja-patch base.apk patched.apk --fps 120 --free-store \
    --name-editor obb/main.13300053.com.naturalmotion.clumsyninja.obb
```

1. Tap the arrow at the bottom right, then the button with the ninja.
2. The "Customisation" title bar slides in at the top left. Tap the pencil on it.
3. Type a name and confirm. The name replaces the title.
4. Close the screen. The name is now under the level bar. A tap on the level bar hides it while the XP numbers show.

The belt screen opens each time the ninja reaches a new belt, first at level 3. The name replaces "You" there.

- A name has 14 characters at most. On the belt screen, a name of more than 7 characters gets a smaller font. A
  name with many wide letters, such as `W`, can still be cut off at the edges there.
- Only plain letters, digits and signs stay (ASCII). The patch removes every other character, such as `ł` or `é`. With
  one of those in the name, the game would refuse its own save at the next start and replace it with a new one.
- A save from before the patch keeps working. The game gives every new save the name "Ninja!". Until you choose another
  name, the title is "Customisation", the belt screen says "You" and nothing is under the level bar. To get this back,
  enter `Ninja!`.

The tool reads three screens from the data file, changes their scripts and puts them into the APK. The data file itself
stays as it is, on the computer and on the phone. The game looks for a file in the data file first and in the APK after
that, so the patch swaps the two.

## The save cannot be copied

The save is in `/sdcard/Android/data/com.naturalmotion.clumsyninja/files`. The game creates that folder for itself
alone: adb, USB file transfer and file managers cannot open it, and the Google Play copy forbids `adb backup`.

Every patched copy can back up its own save:

1. Start the game once, so that Android adds the entries to its icon. Leave the game with the Home key: it saves then.
2. Hold the icon of the game and tap "Back up save". Choose a place for the zip file.
3. To put a backup back, hold the icon and tap "Restore save". Choose the file and confirm. The game closes, and the
   progress that was in it is lost.

A backup holds the progress, the coins and gems, the purchases, the name and the photos. It is about 2.5 MB with one
photo. The shader cache stays out of it, so the first start after a restore builds that again. The game checks its save
against an ID that it made at its first start. That ID is in the backup too, so a backup also works after a reinstall
and on another phone.

A computer can do the same over adb:

```sh
save=content://com.naturalmotion.clumsyninja.saves
adb exec-out content read --user 0 --uri $save/save > clumsy-ninja-save.zip    # back up
adb shell content write --user 0 --uri $save/save < clumsy-ninja-save.zip      # restore, in two steps
adb shell content call --user 0 --uri $save --method restore
```

The source of this part is in `src/port/saves`. The tool adds it as `classes3.dex`, with one screen and two providers in
the manifest. Only adb can use the provider for the computer. The code asks for no permission.

`--debuggable` stays for `adb backup` and a debugger. A backup does not need it.

## What the settings page shows

The page ends with the revision and the build version of the game. Every patched copy adds two lines there: the release
of this tool and `ko-fi.com/mattfor`. A tap on the second line opens that page in the browser. The original credits stay
as they are.

## Install the patched copy

> [!CAUTION]
> The patched copy has another signature than the Google Play copy, so Android wants the old one removed first. That
> deletes the progress made so far, and nothing can save it from the Google Play copy.

```sh
adb uninstall com.naturalmotion.clumsyninja
adb install --user 0 patched.apk
adb shell mkdir -p /sdcard/Android/obb/com.naturalmotion.clumsyninja
adb push obb/. /sdcard/Android/obb/com.naturalmotion.clumsyninja/
```

Push the data file before the first start: Android gives it to the game then. The game deletes a data file that it
cannot open, so keep the copy on the computer. To go back, remove the patched copy and install the game from Google Play
again.

A later patched copy that has the same signing key installs over the first one, and the progress stays:
`adb install -r --user 0 patched.apk`.
