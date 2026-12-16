plugins {
    alias(libs.plugins.legacyforge.moddev)
}

apply(from = rootProject.file("build-logic/platform.gradle"))

val coordinate = extra["loaderArtifact"].toString()
legacyForge {
    enable {
        val pinned = coordinate.substringAfterLast(':')
        // Binary patching preserves signatures for the original classes on
        // signed Forge releases. Only use this shortcut on unsigned lines.
        setDisableRecompilation(pinned.substringBefore('-') in setOf("1.19.2", "1.19.4", "1.20.1"))
        if (coordinate.startsWith("net.neoforged:")) neoForgeVersion = pinned
        else forgeVersion = pinned
    }
    runs {
        register("server") { server() }
        register("client") { client() }
    }
    mods {
        register("simplechat") { sourceSet(sourceSets.main.get()) }
    }
}

mixin {
    add(sourceSets.main.get(), "simplechat.refmap.json")
    config("simplechat.mixins.json")
}
repositories {
    maven("https://repo.spongepowered.org/repository/maven-public/") {
        content { includeGroup("org.spongepowered") }
    }
}
dependencies {
    annotationProcessor("org.spongepowered:mixin:${libs.versions.mixin.get()}:processor")
}
tasks.named("createMinecraftArtifacts") { dependsOn("stonecutterGenerate") }
