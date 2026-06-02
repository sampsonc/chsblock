from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="chsblock",
    version="1.0.0",
    description="Educational blockchain implementation - complete cryptocurrency system for learning",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Educational Blockchain Project",
    author_email="learn@blockchain.edu",
    url="https://github.com/your-username/chsblock",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "cryptography>=41.0.0",
        "click>=8.1.0",
        "pytest>=7.4.0",
    ],
    entry_points={
        "console_scripts": [
            "chsblock=chsblock:main",
        ],
    },
    python_requires=">=3.9",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Education",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Education",
        "Topic :: Security :: Cryptography",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP :: Dynamic Content",
        "Topic :: Scientific/Engineering :: Information Analysis",
    ],
    keywords="blockchain cryptocurrency bitcoin education learning cli mining",
    project_urls={
        "Documentation": "https://github.com/your-username/chsblock#readme",
        "Bug Reports": "https://github.com/your-username/chsblock/issues",
        "Source": "https://github.com/your-username/chsblock",
    },
)