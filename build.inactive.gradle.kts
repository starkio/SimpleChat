// Only a source/IDE reference for Stonecutter. Java tasks belong to the selected
// loader project and to :core. No game classpath is resolved for this reference.
plugins { java }

// The Stonecutter plugin wires root sources into every node by convention.
// This reference has neither a loader nor game mappings. Only :core owns
// loader-independent Java compilation in a standalone test invocation.
sourceSets.configureEach {
    java.exclude("**/*.java")
    resources.exclude("**/*")
}
