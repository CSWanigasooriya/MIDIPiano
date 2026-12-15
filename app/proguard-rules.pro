# Add project specific ProGuard rules here.
# You can control the set of applied configuration files using the
# proguardFiles setting in build.gradle.
#
# For more details, see
#   http://developer.android.com/guide/developing/tools/proguard.html

# If your project uses WebView with JS, uncomment the following
# and specify the fully qualified class name to the JavaScript interface
# class:
#-keepclassmembers class fqcn.of.javascript.interface.for.webview {
#   public *;
#}

# Keep line numbers so Play can de-obfuscate crash stack traces using the bundled mapping file,
# while hiding the original source file names.
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile

# MidiDriver 1.29 (local AAR, ships no consumer rules): libmidi.so binds to its native methods
# and fields by name over JNI, so the whole package must keep its names.
-keep class org.billthefarmer.mididriver.** { *; }
-keepclasseswithmembernames class * {
    native <methods>;
}

# WorkManager (transitive via play-services-ads) uses Room 2.2.5, whose consumer rule keeps
# RoomDatabase subclasses but not their constructors. R8 full mode strips the no-arg constructor
# Room instantiates reflectively, crashing androidx.startup at app launch.
-keep class * extends androidx.room.RoomDatabase {
    <init>();
}
