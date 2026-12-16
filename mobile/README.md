# Android WebView Wrapper Instructions

To create a native Android APK for your VocaMaster app, follow these steps:

1. **Install Android Studio**: Download and install Android Studio if you haven't already.
2. **Create a New Project**: 
   - Select "Empty Activity".
   - Name: `VocaMaster`
   - Package Name: `com.vocamaster.app`
   - Language: `Java`
3. **Copy Source Files**:
   - Replace `app/src/main/java/com/vocamaster/app/MainActivity.java` with the provided [MainActivity.java](file:///c:/Users/korea/.gemini/antigravity/scratch/voca-test-app/mobile/MainActivity.java).
   - Replace `app/src/main/res/layout/activity_main.xml` with the provided [activity_main.xml](file:///c:/Users/korea/.gemini/antigravity/scratch/voca-test-app/mobile/activity_main.xml).
   - Replace `app/src/main/AndroidManifest.xml` with the provided [AndroidManifest.xml](file:///c:/Users/korea/.gemini/antigravity/scratch/voca-test-app/mobile/AndroidManifest.xml).
4. **Internet Permission**: The provided `AndroidManifest.xml` already includes the internet permission and `usesCleartextTraffic="true"` to allow connecting to your local PC.
5. **Build APK**:
   - In Android Studio, go to `Build` -> `Build Bundle(s) / APK(s)` -> `Build APK(s)`.
   - Once finished, you will have a `.apk` file that you can install on your phone!

**Note**: Ensure your phone and PC are on the same Wi-Fi network. The `MainActivity.java` is already configured with your PC's current local IP: `192.168.45.188`.
