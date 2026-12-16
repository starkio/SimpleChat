// Forge 50+ ships Mojang names at runtime, including releases before 26.1.
plugins {
    java
    alias(libs.plugins.forgegradle)
}

apply(from = rootProject.file("build-logic/platform.gradle"))

val forgeCoordinate = extra["loaderArtifact"].toString()
val game = forgeCoordinate.substringAfterLast(':').substringBefore('-')
minecraft {
    if (game.startsWith("1.")) mappings("official", game)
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

dependencies {
    implementation(minecraft.dependency(forgeCoordinate))
}
