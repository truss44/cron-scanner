from setuptools import setup, find_namespace_packages

with open('README.md', 'r', encoding='utf-8') as f:
    long_description = f.read()

setup(
    name='cron-scanner',
    version='1.4.0',
    description='A tool to scan and analyze crontab entries within a specified time range',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Tracey Russell',
    url='https://github.com/truss44/cron-scanner',
    # Namespace discovery so the data-only cron_scanner/assets folder is a
    # proper package (plain find_packages() makes setuptools warn about it).
    packages=find_namespace_packages(
        include=['cron_scanner', 'cron_scanner.*'],
        exclude=['*.__pycache__']),
    package_data={'cron_scanner': ['assets/*']},
    include_package_data=True,
    install_requires=[
        'pandas>=3.0.0',
        'openpyxl>=3.1.0',
        'reportlab>=5.0.0',
        'python-dateutil>=2.9.0',
        'croniter>=6.0.0',
        'cron-descriptor>=2.0.6',
        'Pillow>=11.0.0',
    ],
    extras_require={
        'dev': ['pytest>=8.0.0'],
    },
    entry_points={
        'console_scripts': [
            'cron-scanner=cron_scanner.scanner:main',
        ],
        'gui_scripts': [
            'cron-scanner-gui=cron_scanner.gui:main',
        ],
    },
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Intended Audience :: System Administrators',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Operating System :: OS Independent',
        'Topic :: System :: Systems Administration',
        'Topic :: Utilities',
        'Environment :: X11 Applications :: Tk',
        'Environment :: Win32 (MS Windows)',
    ],
    python_requires='>=3.11',
)
