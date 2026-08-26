project(
    'nyxfolio',
    'python',
    version: '0.1.0',
    meson_version: '>=0.62',
    default_options: [
        'warning_level=2',
    ],
)

python = import('python').find_installation('python3')
pygobject = dependency('pygobject-3.0', version: '>=3.42')
pycairo = dependency('pycairo', version: '>=1.20')

install_data(
    'src/main.py',
    'src/app.py',
    'src/core/__init__.py',
    'src/core/book.py',
    'src/core/library.py',
    'src/core/renderer.py',
    'src/ui/__init__.py',
    'src/ui/window.py',
    'src/ui/viewer.py',
    'src/ui/sidebar.py',
    'src/ui/controls.py',
    'src/utils/__init__.py',
    'src/utils/config.py',
    'src/utils/file_utils.py',
    install_dir: python.get_install_dir() / 'nyxfolio',
)

install_data(
    'data/com.nyxfolio.nyxfolio.desktop',
    install_dir: get_option('datadir') / 'applications',
)

install_data(
    'data/com.nyxfolio.nyxfolio.metainfo.xml',
    install_dir: get_option('datadir') / 'metainfo',
)

subdir('resources')
