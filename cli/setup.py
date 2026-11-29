from setuptools import setup, find_packages

setup(
    name="rea-cli",
    version="2.0.0",
    packages=find_packages(),
    install_requires=["httpx>=0.27"],
    entry_points={
        "console_scripts": [
            "rea=rea_cli.main:main",
        ],
    },
    python_requires=">=3.10",
)
