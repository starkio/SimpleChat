plugins {
    id("dev.kikugie.loom-back-compat")
}

apply(from = rootProject.file("build-logic/platform.gradle"))

val mc = stonecutter.current.version
val isQuilt = name.endsWith("-quilt")
val fabric = extra["fabricArtifact"].toString()
val targetArtifact = extra["loaderArtifact"].toString()
repositories {
    mavenCentral()
    if (isQuilt) maven("https://maven.quiltmc.org/repository/release/") {
        content { includeGroup("org.quiltmc") }
    }
}

dependencies {
    minecraft("com.mojang:minecraft:$mc")
    if (stonecutter.current.parsed < "26") mappings(loom.officialMojangMappings())
    modImplementation(fabric)
    if (isQuilt) compileOnly(targetArtifact) { isTransitive = false }
}

loom {
    runs.named("server") {
        server()
        runDirectory.set(layout.projectDirectory.dir("run"))
    }
}

tasks.named<JavaExec>("runServer") {
    standardInput = System.`in`
}

if (isQuilt) {
    val jdk = javaToolchains.launcherFor {
        languageVersion.set(JavaLanguageVersion.of(java.targetCompatibility.majorVersion))
    }
    val python = providers.environmentVariable("PYTHON").getOrElse("python")
    val nativeServer = tasks.register<Exec>("runQuiltServer") {
        group = "fabric"
        description = "Start the packaged mod with the native Quilt server profile."
        dependsOn("collectRelease")
        workingDir(rootProject.projectDir)
        standardInput = System.`in`
        commandLine(python, "scripts/quilt_server.py", project.name, jdk.get().executablePath)
    }
    tasks.named("runServer") {
        dependsOn(nativeServer)
        onlyIf("Quilt server is launched by runQuiltServer instead of Fabric's development launcher") { false }
    }
}
