# ADU.EDU.ET Windows PC App

## Quick start (requires Python 3.10+)
1. Extract this ZIP to a folder on your Windows PC.
2. Double-click `START_PC_APP.bat`.
3. The first launch installs the required Python packages, then opens ADU.EDU.ET in a desktop window.

## Build a standalone Windows EXE
1. On a Windows PC with Python 3.10+ installed, extract this ZIP.
2. Double-click `INSTALL_PC_APP.bat` and wait for the build to finish.
3. The executable will be created at `dist\\ADU_EDU_ET.exe`.
4. Double-click the EXE to run the app. Its database and uploaded files are stored in `%LOCALAPPDATA%\\ADU_EDU_ET` so they persist between launches.

The EXE must be built on Windows; this package includes the Windows build script but does not contain a precompiled EXE.

## First admin login
- Email: `admin@adu.edu.et`
- Password: `ChangeMe123!`

Change the default password immediately. This starter app is intended for local testing; before public deployment, configure a strong secret key, HTTPS, backups, and production hosting/security.
