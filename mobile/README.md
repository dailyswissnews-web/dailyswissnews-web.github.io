# Daily Swiss News – App (iOS, later Android)

Expo / React Native app. Reads the website's JSON API (`https://dailyswissnews.ch/api/v1/`,
built by `site/app.py`), so every new article on the site appears in the app at once.

* Screens: Aktuell (feed), Rubriken → category feed, Beitrag (article), Info (links, privacy, follow box)
* Offline: last loaded feeds and articles are kept on the device (AsyncStorage)
* Ads: Google AdMob banners only (one in the list every 6 items, one at the end of an article),
  Google consent form (UMP) + Apple tracking prompt, never full-screen ads.
  Real ad unit ids go in `src/config.ts` (`AD_UNITS`) and the AdMob app ids in `app.json`
  (currently Google's official test app ids). Without unit ids a release build shows no ads.
* Store texts and screenshots (iPhone, 1206×2622): `store/`

## Commands
```
npm install
npx tsc --noEmit                      # type check
npx expo export -p ios -p web         # bundles compile
npx expo start --web                  # preview in the browser (no ads on web)
eas build -p ios --profile production # build on Expo's servers (needs Expo + Apple accounts)
eas submit -p ios                     # upload to App Store Connect
```

## AdMob (für Version 1.0.1)
- AdMob-App (iOS): `ca-app-pub-7851540491632888~7897619857` → in app.json beim Plugin `react-native-google-mobile-ads` als `iosAppId` eintragen.
- Banner-Anzeigenblock (iOS): `ca-app-pub-7851540491632888/2785940157` (bereits in src/config.ts).
- DSGVO-Einwilligungsmeldung (UMP) ist in AdMob veröffentlicht (Deutsch + Englisch, mit „Nicht einwilligen“).
- Aktivieren: src/ads.admob.tsx.txt → src/ads.tsx, Plugins/Deps wieder hinzufügen, App-Datenschutz in App Store Connect anpassen.
