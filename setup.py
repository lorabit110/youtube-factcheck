from setuptools import setup, find_packages

setup(
    name="ytfactcheck",
    version="0.1.0",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    install_requires=[
        "click>=8.0.0",
        "pyyaml>=6.0",
        "jinja2>=3.0.0",
        "youtube-transcript-api>=0.6.0",
        "requests>=2.28.0",
    ],
    entry_points={
        "console_scripts": [
            "ytfactcheck=ytfactcheck.cli:cli",
        ],
    },
    python_requires=">=3.10",
)
