plugins {
    alias(libs.plugins.neoforged.moddev)
}

apply(from = rootProject.file("build-logic/platform.gradle"))
// These short-lived NeoForge lines predate the .module publication.
if (name.substringBefore('-') in setOf("1.20.2", "1.20.3", "1.20.5")) {
    apply(from = rootProject.file("build-logic/forge-neoforge-pom.gradle"))
}

neoForge {
    val pinnedVersion = project.extra["loaderArtifact"].toString().substringAfterLast(':')
    enable {
        version = pinnedVersion
        // Use ModDevGradle's binary pipeline for packaging. Keep sources for IDE debugging.
        if (gradle.startParameter.taskNames.any { it.endsWith("buildAndCollect") }) {
            setDisableRecompilation(true)
        }
    }
    runs {
        register("server") { server() }
        register("client") { client() }
    }
    mods {
        register("simplechat") { sourceSet(sourceSets.main.get()) }
    }
}

tasks.named("createMinecraftArtifacts") { dependsOn("stonecutterGenerate") }
