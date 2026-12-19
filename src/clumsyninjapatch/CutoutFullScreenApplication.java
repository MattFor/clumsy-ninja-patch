package clumsyninjapatch;

import android.app.Activity;
import android.app.Application;
import android.app.NativeActivity;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowManager;

// The game draws at the size of the whole display. Android keeps a full-screen window below a display
// cutout, so the picture was squeezed into that window and a touch landed above the finger.
// This lets the game window cover the cutout. clumsy-ninja-patch names it as the application class.
//
// Build (the result is CUTOUT_DEX in bin/clumsy-ninja-patch, base64):
//   javac --release 8 -cp "$ANDROID_HOME/platforms/android-30/android.jar" -d out src/clumsyninjapatch/*.java
//   d8 --release --min-api 21 --lib "$ANDROID_HOME/platforms/android-30/android.jar" --output out out/clumsyninjapatch/*.class
public class CutoutFullScreenApplication extends Application implements Application.ActivityLifecycleCallbacks {
	@Override
	public void onCreate() {
		super.onCreate();
		registerActivityLifecycleCallbacks(this);
	}

	@Override
	public void onActivityCreated(Activity activity, Bundle state) {
		if (Build.VERSION.SDK_INT >= 28 && activity instanceof NativeActivity) {
			WindowManager.LayoutParams attrs = activity.getWindow().getAttributes();
			attrs.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
			activity.getWindow().setAttributes(attrs);
		}
	}

	@Override
	public void onActivityStarted(Activity activity) {}

	@Override
	public void onActivityResumed(Activity activity) {}

	@Override
	public void onActivityPaused(Activity activity) {}

	@Override
	public void onActivityStopped(Activity activity) {}

	@Override
	public void onActivitySaveInstanceState(Activity activity, Bundle state) {}

	@Override
	public void onActivityDestroyed(Activity activity) {}
}
