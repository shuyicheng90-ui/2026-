# -*- mode: python ; coding: utf-8 -*-

hiddenimports = [
    'PyQt5',
    'cv2',
    'ultralytics',
    'ultralytics.engine',
    'ultralytics.models',
    'ultralytics.nn',
    'ultralytics.utils',
    'ultralytics.data',
    'torch',
    'torchvision',
]

excludes = [
    'onnx',
    'onnxruntime',
    'onnxslim',
    'IPython',
    'jupyter',
    'notebook',
    'tensorboard',
    'torch.testing',
    'torch.distributed',
    'matplotlib.tests',
    'pytest',
]

a = Analysis(
    ['control_app.py'],
    pathex=['.'],
    binaries=[],
    datas=[('user_settings.json', '.')],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='RobotControl',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='RobotControl',
)
