# Native QR lab

Requires macOS and Swift with CoreImage/Vision/ImageIO/UniformTypeIdentifiers. No package download or network. In a fresh directory, save qr_lab.swift and run `swift qr_lab.swift ./qr-results`. The script writes24 original PNGs and native-results.json. Exact expected/returned payloads are recorded per case; limits are explicit. Do not treat image-area loss as codeword loss.
