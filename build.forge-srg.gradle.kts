// LegacyForge ModDev covers 1.17..1.20.1. Earlier MCP configs and
// later Forge versions using SRG need ForgeGradle with Renamer.
plugins {
    java
    alias(libs.plugins.forgegradle)
    alias(libs.plugins.renamer)
}

apply(from = rootProject.file("build-logic/platform.gradle"))

val forgeCoordinate = extra["loaderArtifact"].toString()
val game = forgeCoordinate.substringAfterLast(':').substringBefore('-')
minecraft {
    mappings("official", game)
    runs {
        configureEach { workingDir = layout.projectDirectory.dir("run") }
        register("client")
        register("server") { args("--nogui") }
    }
}
repositories {
    minecraft.mavenizer(this)
    maven(fg.forgeMaven)
    maven(fg.minecraftLibsMaven)
}

renamer.enableMixinRefmaps {
    config("simplechat.mixins.json")
    refMap = "simplechat.refmap.json"
}
renamer.classes("reobfJar", tasks.named<Jar>("jar")) {
    archiveClassifier = "srg"
    mappings(renamer.mixin.generatedMappings)
}

dependencies {
    implementation(minecraft.dependency("simplechat-$game", forgeCoordinate))
    annotationProcessor("org.spongepowered:mixin:${libs.versions.mixin.get()}:processor")
}
renamer.mappings(minecraft.getDependency("simplechat-$game").toSrg)
