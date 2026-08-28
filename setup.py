from setuptools import setup, find_packages

setup(
    name="tangods_peakfit",
    version="0.0.1",
    description="PeakFit Tango Device Server",
    author="Martin Hennecke",
    author_email="hennecke@mbi-berlin.de",
    python_requires=">=3.6",
    entry_points={"console_scripts": ["PeakFit = tangods_peakfit:main"]},
    license="MIT",
    packages=["tangods_peakfit"],
    install_requires=["pytango"],
    url="https://github.com/MBI-Div-b/pytango-peakfit",
    keywords=[
        "tango device",
        "tango",
        "pytango",
        "peakfit",
    ],
)
