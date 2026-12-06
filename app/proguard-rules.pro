# ProGuard Rules for BFCL DGWMS / SolveGate™ Enterprise Release APK

# Retain Data Models & Serialization for Retrofit / Gson
-keepclassmembers class * {
    @com.google.gson.annotations.SerializedName <fields>;
}
-keep class com.solveunsolved.dgwms.model.** { *; }
-keep class com.solveunsolved.dgwms.network.** { *; }
-keep class com.solveunsolved.dgwms.db.** { *; }

# Retain Retrofit Annotations & Interfaces
-keepattributes Signature
-keepattributes *Annotation*
-keepattributes EnclosingMethod
-keepattributes InnerClasses
-dontwarn retrofit2.**
-keep class retrofit2.** { *; }

# Retain Room Database Entities & DAOs
-keepclassmembers class * extends androidx.room.RoomDatabase {
    <methods>;
}
-dontwarn androidx.room.**

# Obfuscate Android Activities & View Models while keeping entry points
-keep public class * extends android.app.Activity
-keep public class * extends android.app.Application
-keep public class * extends android.app.Service
-keep public class * extends android.content.BroadcastReceiver
-keep public class * extends android.content.ContentProvider
