import groovy.json.JsonSlurper

// Adapted from stonecutter-mod-template (see .upstream/).
pluginManagement {
    val ciPlugins = providers.environmentVariable("SIMPLECHAT_GRADLE_PLUGINS").orNull
    val googleMavenMirror = providers.environmentVariable("SIMPLECHAT_MAVEN_MIRROR").orNull == "google"
    val googleMavenUrl = "https://maven-central.storage-download.googleapis.com/maven2"
    if (ciPlugins != null) {
        resolutionStrategy.eachPlugin {
            when (requested.id.id) {
                "dev.kikugie.stonecutter" -> useModule("dev.kikugie:stonecutter:${requested.version}")
                "dev.kikugie.loom-back-compat" -> useModule("dev.kikugie:loom-back-compat:${requested.version}")
            }
        }
    }
    repositories {
        if (ciPlugins != null) {
            exclusiveContent {
                forRepository {
                    maven(uri(ciPlugins)) {
                        metadataSources { artifact() }
                    }
                }
                filter {
                    includeModule("dev.kikugie", "stonecutter")
                    includeModule("dev.kikugie", "loom-back-compat")
                }
            }
        }
        exclusiveContent {
            forRepository { gradlePluginPortal() }
            filter { includeGroup("gradle.plugin.org.jetbrains.gradle.plugin.idea-ext") }
        }
        mavenCentral {
            if (googleMavenMirror) url = uri(googleMavenUrl)
            content { excludeGroupByRegex("net[.]neoforged[.]moddev.*") }
        }
        maven("https://maven.fabricmc.net/") { content { includeGroupByRegex("net[.]fabricmc.*") } }
        maven("https://maven.neoforged.net/releases/") { content { includeGroupByRegex("net[.]neoforged.*") } }
        maven("https://maven.minecraftforge.net/") { content { includeGroupByRegex("net[.]minecraftforge.*") } }
        gradlePluginPortal {
            content {
                includeGroup("dev.kikugie.stonecutter")
                includeModule("dev.kikugie", "stonecutter")
            }
        }
        maven("https://maven.kikugie.dev/releases") { content { includeGroupByRegex("dev[.]kikugie.*") } }
        gradlePluginPortal()
        maven(if (googleMavenMirror) "https://repo.maven.apache.org/maven2" else googleMavenUrl) {
            name = "MavenCentralMirror"
            content { excludeGroupByRegex("net[.]neoforged[.]moddev.*") }
        }
    }
}

plugins {
    id("dev.kikugie.stonecutter") version "0.10.1"
    id("dev.kikugie.loom-back-compat") version "0.4.1"
}

if (providers.environmentVariable("SIMPLECHAT_MAVEN_MIRROR").orNull == "google") {
    val mirror = uri("https://maven-central.storage-download.googleapis.com/maven2")
    gradle.beforeProject {
        repositories.withType<MavenArtifactRepository>().configureEach {
            if (url.toString().trimEnd('/') == "https://repo.maven.apache.org/maven2") {
                url = mirror
            }
        }
    }
}

rootProject.name = "simplechat"
include("core")
project(":core").projectDir = file("build-logic/core")
val vcs = "1.20.1-fabric"
val requested = providers.gradleProperty("target").orNull
val active = file(".sc_active_version").readText().trim()
val tasksRequested = gradle.startParameter.taskNames
val chosen = requested ?: if (tasksRequested.isEmpty() || tasksRequested.any { it.endsWith("runServer") || it.endsWith("runClient") }) active else null
val rows = (JsonSlurper().parse(file("versions/matrix.json")) as Map<*, *>)["targets"] as List<*>
val targets = rows.map { it as Map<*, *> }.associateBy { it["id"] as String }
require(chosen == null || chosen in targets) { "Unknown target: $chosen" }
require(vcs in targets && active in targets) { "Missing source or IDE version in matrix" }

// An isolated invocation configures only the selected game's development kit.
// Stonecutter always knows the source version, even during a cross-build.
stonecutter {
    create(rootProject) {
        for (id in listOfNotNull(vcs, active, chosen).distinct()) {
            val row = targets.getValue(id)
            val loader = row["loader"] as String
            val script = when {
                id != chosen -> "inactive"
                loader == "quilt" -> "fabric"
                loader == "neoforge" && row["minecraft"] == "1.20.1" -> "forge"
                loader == "forge" && row["minecraft"] in setOf("1.16.5", "1.20.4") -> "forge-srg"
                loader == "forge" && (row["java"] as Number).toInt() >= 21 ->
                    if (tasksRequested.any { it.endsWith("buildAndCollect") } &&
                        providers.gradleProperty("forgePatched").orNull != "true") "forge-named" else "forge-modern"
                else -> loader
            }
            version(id, row["minecraft"] as String).buildscript = "build.$script.gradle.kts"
        }
        vcsVersion = vcs
    }
}
