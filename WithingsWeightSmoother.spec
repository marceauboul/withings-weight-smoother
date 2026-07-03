# PyInstaller build spec for the macOS .app.
# Build with:  pyinstaller WithingsWeightSmoother.spec
# Produces:    dist/Withings Weight Smoother.app

block_cipher = None

a = Analysis(
    ['desktop.py'],
    pathex=[],
    binaries=[],
    # Bundle the HTML templates as read-only resources (found via _MEIPASS).
    datas=[('templates', 'templates')],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WithingsWeightSmoother',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # windowed (GUI/menu-bar) app, no terminal
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='WithingsWeightSmoother',
)

app = BUNDLE(
    coll,
    name='Withings Weight Smoother.app',
    icon=None,
    bundle_identifier='com.withings-weight-smoother.app',
    info_plist={
        # Menu-bar-only app: no dock icon, no default window needed.
        'LSUIElement': True,
        'CFBundleName': 'Withings Weight Smoother',
        'CFBundleDisplayName': 'Withings Weight Smoother',
        'CFBundleShortVersionString': '1.0.2',
        'NSHighResolutionCapable': True,
    },
)
