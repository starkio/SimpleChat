// Forge 50+ production uses official names. Package against the game and the
// pinned FML modules directly. ForgeGradle still owns the patched dev runtime.
plugins {
    id("dev.kikugie.loom-back-compat")
}

apply(from = rootProject.file("build-logic/platform.gradle"))

val mc = stonecutter.current.version
val fml = extra["loaderArtifact"].toString().substringAfterLast(':')
repositories {
    exclusiveContent {
        forRepository {
            maven("https://maven.minecraftforge.net/") {
                metadataSources { artifact() }
            }
        }
        filter {
            includeGroup("net.minecraftforge")
            includeGroup("org.spongepowered")
        }
    }
}

dependencies {
    minecraft("com.mojang:minecraft:$mc")
    if (stonecutter.current.parsed < "26") mappings(loom.officialMojangMappings())
    for (module in listOf("fmlcore", "javafmllanguage", "fmlloader")) {
        compileOnly("net.minecraftforge:$module:$fml") { isTransitive = false }
    }
    val mixin = if (mc == "1.20.6") libs.versions.mixin.get() else "0.8.7"
    compileOnly("org.spongepowered:mixin:$mixin") { isTransitive = false }
    if (mc == "1.21") {
        // The dedicated server ships this version with Forge 51.0.33.
        compileOnly("com.electronwill.night-config:core:3.7.3") { isTransitive = false }
    }
    if (stonecutter.current.parsed >= "1.21" && stonecutter.current.parsed <= "1.21.5") {
        // Signatures exposed by the loader and Mixin. These are supplied by Forge at runtime.
        compileOnly("org.ow2.asm:asm-tree:9.7")
        compileOnly("net.minecraftforge:forgespi:7.1.5") { isTransitive = false }
        compileOnly("org.apache.maven:maven-artifact:3.8.8") { isTransitive = false }
    }
}
