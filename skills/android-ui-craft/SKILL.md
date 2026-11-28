# Android UI/UX Craft, Motion & Haptics Skill (AutoAPK v2)

Read this skill **before** writing any Kotlin UI code. Every app built in AutoAPK must feel like a flagship, Play-Store-ready native Android app—never a barebones prototype or generic AI slop.

---

## 1. Mandatory Design-First Step (`DESIGN.md`)
Before editing `MainActivity.kt` or creating screens, write `DESIGN.md` inside the app root (`workspace/apps/<app_name>/DESIGN.md`) with:
1. **Visual Direction & Environment:** Decide where the user uses this app (e.g., dark room for a flashlight, bright sunlight for a fitness/utility tracker) and pick a cohesive aesthetic.
2. **Color Palette (WCAG AA >= 4.5:1):**
   - Pick **1 dominant brand accent** + 1 complementary secondary tint + clean neutral tonal surfaces.
   - Never use default uncustomized Material purple or random multi-color "AI startup" gradients.
   - Support dark mode naturally with true dark/slate surfaces (`#0B0D12` / `#141821`) and crisp light surfaces (`#F7F8FA` / `#FFFFFF`).
3. **Typography & Hierarchy:** Use clear Material 3 type scale (`displaySmall` / `headlineMedium` for hero numbers/titles, `titleMedium` for sections, `bodyMedium` for content, `labelMedium` for metadata). Never cram walls of text.
4. **Motion & Haptic Map:** List every primary control, its spring animation, and its exact `AppHaptics` call.

---

## 2. Anti-Slop Visual Rules (Zero Exceptions)
- **No card-inside-card nesting:** Use spacing, tonal surface steps (`surfaceContainerLow`, `surfaceContainer`, `surfaceContainerHigh`), and typography weight to create hierarchy—not boxes inside boxes.
- **Concentric corner radii:** When a rounded element sits inside a rounded container with padding `P`, use `innerRadius = max(4.dp, outerRadius - P)` so corners align optically.
- **Generous touch targets:** Every clickable button, icon, or chip MUST be at least `48.dp × 48.dp`.
- **Clean copy:** No placeholder labels, no repeating the screen title inside a subtitle, no raw technical error stack traces shown to users.
- **Real vector icons:** Always use `androidx.compose.material:material-icons-extended` (`Icons.Rounded.*`) or clean custom `Canvas` / `VectorDrawable` artwork—never emoji placeholders or blank boxes.

---

## 3. Spring-Based Motion Physics (Material 3 Expressive)
Replace robotic fixed-duration linear tweens with spring physics (pre-bundled in `ui/UiFeedback.kt`):
- **Press feedback:** Apply `Modifier.bouncyClick { ... }` on hero buttons, toggles, and interactive cards so they compress smoothly (`0.95f`) using `graphicsLayer` with zero recomposition lag.
- **State transitions:** Use `animateColorAsState`, `animateDpAsState`, and `animateFloatAsState` with `ExpressiveMotion.bouncySpring` or `ExpressiveMotion.snappySpring`.
- **Rich visual feedback:** For hero controls (like a flashlight power dial, timer ring, or media player), draw layered ambient glow, progress arcs, or smooth state-driven Canvas/Lottie animations (`com.airbnb.android:lottie-compose` is pre-installed).
- **Animated screen/content transitions:** Use `AnimatedContent` and `AnimatedVisibility` instead of abruptly popping elements in and out.

---

## 4. Real Android Haptics (`AppHaptics` in `ui/UiFeedback.kt`)
Every scaffolded app includes `AppHaptics` (API-safe wrapper around `View.performHapticFeedback`). Wire haptics intentionally:
- **Primary toggles / power switches:** `haptics.toggleOn()` / `haptics.toggleOff()`
- **Sliders, dials, steppers, strobe frequency ticks:** `haptics.tick()` (only when the stepped value changes, never on every raw pixel drag)
- **Save / success / completion:** `haptics.confirm()`
- **Validation error / destructive action / blocked state:** `haptics.reject()`
- **Standard taps:** `haptics.tap()`

---

## 5. Stability, Edge-to-Edge & Hardware Safety
- **Edge-to-edge layout:** Always keep `enableEdgeToEdge()` in `MainActivity` and respect `Scaffold` `innerPadding` / `Modifier.statusBarsPadding()` / `Modifier.navigationBarsPadding()` so UI never hides behind the status bar or gesture bar.
- **Unidirectional state:** Keep business logic and hardware/network calls off the main thread (`Dispatchers.IO` or `rememberCoroutineScope`) inside `try/catch` blocks with clean user-facing fallback states.
- **Hardware checks:** Before accessing camera flash, sensors, Bluetooth, or vibration, check availability (e.g. `packageManager.hasSystemFeature(PackageManager.FEATURE_CAMERA_FLASH)`) and degrade gracefully on emulators or unsupported phones without crashing.
- **Splash screen:** Keep `installSplashScreen()` before `super.onCreate(savedInstanceState)` in `MainActivity.kt`.
