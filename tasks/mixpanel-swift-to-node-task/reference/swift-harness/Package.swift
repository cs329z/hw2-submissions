// swift-tools-version:5.9

import PackageDescription

let package = Package(
    name: "MixpanelHarness",
    platforms: [.macOS(.v13)],
    dependencies: [
        // The exact upstream source shipped to the agent in environment/mixpanel-source.
        .package(path: "../../environment/mixpanel-source")
    ],
    targets: [
        .executableTarget(
            name: "MixpanelHarness",
            dependencies: [.product(name: "Mixpanel", package: "mixpanel-source")]
        )
    ]
)
