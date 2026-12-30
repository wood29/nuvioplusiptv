#!/usr/bin/env python3
"""Turns a checkout of Nuvio for Apple TV into avonioTV Home: name, icon, app ID.

Usage: apply.py <checkout>. Every change must find its text exactly as expected;
if a new Nuvio release moved something, this stops instead of building half a rebrand.
"""
import pathlib, plistlib, re, shutil, sys

ROOT = pathlib.Path(sys.argv[1]).resolve()
TV = ROOT / "tvosApp"
APP = TV / "NuvioTV"
CAT = APP / "Images.xcassets"
ASSETS = pathlib.Path(__file__).resolve().parent / "assets"
NAME = "avonioTV Home"
OLD_ID, NEW_ID = "com.pyksel.nuviotvos", "com.wood29.avoniotv"


def sub(path, old, new, count=1):
    text = path.read_text()
    found = text.count(old)
    if found != count:
        sys.exit(f"{path.relative_to(ROOT)}: expected {count} x {old!r}, found {found}")
    path.write_text(text.replace(old, new))


def put(asset, target):
    if not target.exists():
        sys.exit(f"missing picture in Nuvio: {target.relative_to(ROOT)}")
    shutil.copyfile(ASSETS / asset, target)


# App ID, and no Nuvio alternate icons (the primary icon is ours)
project = TV / "Project.swift"
sub(project, f'let bundleID = "{OLD_ID}"', f'let bundleID = "{NEW_ID}"')
text = project.read_text()
text, n = re.subn(r'"ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES": "[^"]*"',
                  '"ASSETCATALOG_COMPILER_ALTERNATE_APPICON_NAMES": ""', text)
if n != 1:
    sys.exit("Project.swift: alternate icon names not found")
project.write_text(text)

# Permissions: app group (Top Shelf) and iCloud settings, both under our own ID
for path in (APP / "NuvioTV.entitlements", TV / "TopShelf/TopShelf.entitlements"):
    data = plistlib.loads(path.read_bytes())
    data["com.apple.security.application-groups"] = [f"group.{NEW_ID}"]
    if "com.apple.developer.ubiquity-kvstore-identifier" in data:
        data["com.apple.developer.ubiquity-kvstore-identifier"] = f"$(TeamIdentifierPrefix){NEW_ID}"
    # The app does not use push messages or web links.
    data.pop("aps-environment", None)
    data.pop("com.apple.developer.associated-domains", None)
    path.write_bytes(plistlib.dumps(data))
shelf_feed = APP / "Sources/Core/TopShelf/TopShelfFeed.swift"
if f"group.{OLD_ID}" in shelf_feed.read_text():
    shelf_feed.write_text(shelf_feed.read_text().replace(f"group.{OLD_ID}", f"group.{NEW_ID}"))

# Name on the Apple TV Home Screen
info = APP / "Info.plist"
data = plistlib.loads(info.read_bytes())
data["CFBundleDisplayName"] = NAME
data["ITSAppUsesNonExemptEncryption"] = False
data["NSLocalNetworkUsageDescription"] = "To play from servers and drives on your home network."
# Left over from the phone app; the asset catalog supplies the Apple TV icon.
for key in ("CFBundleIconFile", "CFBundleIcons", "LSMinimumSystemVersion"):
    data.pop(key, None)
info.write_bytes(plistlib.dumps(data))
shelf_info = TV / "TopShelf/Info.plist"
data = plistlib.loads(shelf_info.read_bytes())
data["CFBundleDisplayName"] = NAME
shelf_info.write_bytes(plistlib.dumps(data))

# Pictures
brand = CAT / "AppIcon.brandassets"
for layer, small in (("Back", "back"), ("Front", "front")):
    put(f"store_{small}.png", brand / f"App Icon - App Store.imagestack/{layer}.imagestacklayer/Content.imageset/content.png")
    put(f"{small}.png", brand / f"App Icon.imagestack/{layer}.imagestacklayer/Content.imageset/content.png")
    put(f"{small}@2x.png", brand / f"App Icon.imagestack/{layer}.imagestacklayer/Content.imageset/content@2x.png")
for s in ("", "@2x"):
    put(f"shelf{s}.png", brand / f"Top Shelf Image.imageset/content{s}.png")
    put(f"shelfwide{s}.png", brand / f"Top Shelf Image Wide.imageset/content{s}.png")
    put(f"wordmark{s}.png", CAT / f"BrandWordmark.imageset/wordmark{s}.png")
put("wordmark_large.png", CAT / "NuvioWordmark.imageset/NuvioWordmark.png")
for f in ("image.png", "image@2x.png", "image@3x.png"):
    put("splash.png", CAT / f"SplashScreenLegacy.imageset/{f}")
put("banner.png", APP / "NuvioLaunchBanner.png")
put("icon.png", APP / "Resources/AppIcon.png")
put("icon.png", CAT / "NuvioIconPreviewClassic.imageset/preview.png")
# Splash background: the brand's navy
colour = CAT / "SplashScreenBackground.colorset/Contents.json"
sub(colour, '"blue": "0.0156862745098039"', '"blue": "0.1411764705882353"')
sub(colour, '"green": "0.0156862745098039"', '"green": "0.0470588235294118"')
sub(colour, '"red": "0.00784313725490196"', '"red": "0.0117647058823529"')

branding = APP / "Sources/UI/Branding/NuvioBranding.swift"
# The launch animation draws the word "nuvio"; show our still logo instead.
sub(branding, "if reduceMotion || !hasAnimation { return nameOnly ? .wordmark : .banner }\n",
    "if reduceMotion || !hasAnimation || nameOnly || nuvioBranding { return nameOnly ? .wordmark : .banner }\n")
sub(branding, 'case .classic: return "NuvioTVOS"', f'case .classic: return "{NAME}"')
sub(branding, "    var id: String { rawValue }\n\n    var label: String {\n        switch self {\n        case .original:",
    "    /// avonioTV Home has one icon.\n    static var allCases: [NuvioAppIcon] { [.classic] }\n\n"
    "    var id: String { rawValue }\n\n    var label: String {\n        switch self {\n        case .original:")
# The Christmas hat is drawn to fit Nuvio's lettering.
sub(branding, "        enabled && isChristmas(date)\n", "        false\n")

# Updates are installed from the MacBook, not from Nuvio's GitHub page.
sub(APP / "Sources/Core/Updates/ReleaseUpdateService.swift",
    "isEnabled = (defaults.object(forKey: Self.enabledKey) as? Bool) ?? true",
    "isEnabled = false")

# Live TV is why this app exists: on from the start (Nuvio hides it until it is switched on).
KEY = "SettingsKey.nativeIPTVEnabled"
APPSTORAGE = f"@AppStorage({KEY}) private var nativeIPTVEnabled = "
READ, READ_ON = f"ProfileSettings.current.bool(forKey: {KEY})", f"(ProfileSettings.current.object(forKey: {KEY}) as? Bool ?? true)"
main = APP / "Sources/NuvioTVApp.swift"
sub(main, APPSTORAGE + "false", APPSTORAGE + "true", 2)
sub(main, READ, READ_ON, 3)
sub(main, f"defaults.object(forKey: {KEY}) as? Bool ?? false", f"defaults.object(forKey: {KEY}) as? Bool ?? true")
sub(main, f"bool({KEY}, false)", f"bool({KEY}, true)")
sub(APP / "Sources/UI/Settings/SettingsView.swift", APPSTORAGE + "false", APPSTORAGE + "true")
sub(APP / "Sources/UI/Settings/WhatsNewSettingsView.swift", APPSTORAGE + "false", APPSTORAGE + "true")
sub(APP / "Sources/UI/Downloads/DownloadsView.swift", READ, READ_ON)

print("avonioTV Home applied")
