# avonioTV Home for Apple TV

Builds avonioTV Home for Apple TV 4K from Nuvio's Apple TV app
([bobsupra/NuvioTVOS](https://github.com/bobsupra/NuvioTVOS), GPL-3.0) with our own name, icon and app ID.
The rest of the app is unchanged; all credit goes to its authors.

- `appletv/UPSTREAM`: the Nuvio release used. Change the tag and commit to update.
- `appletv/apply.py`: the changes we make.
- `.github/workflows/appletv.yml`: test build on every push, TestFlight when the commit message says so.
