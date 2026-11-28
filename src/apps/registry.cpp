// The list of apps on the home menu. Add new apps here.
#include "../app.h"

extern const App DRESSUP_APP;
extern const App WIFI_APP;  // lives in main.cpp

const App *const APPS[] = {
    &DRESSUP_APP,
    &WIFI_APP,
};
const int APP_COUNT = sizeof(APPS) / sizeof(APPS[0]);
