/// AdMob service — stub for Phase 1, ready for real integration.
///
/// To enable real AdMob:
/// 1. Add your AdMob App ID to AndroidManifest.xml / Info.plist
/// 2. Uncomment the real initialization code below
/// 3. Replace stub methods with real GoogleMobileAds calls
library;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

/// AdMob configuration.
class AdMobConfig {
  /// Your AdMob App ID (set in .env or build config).
  static const appId = 'ca-app-pub-xxxxxxxxxxxxxxxx~yyyyyyyyyy';

  /// Banner ad unit ID.
  static const bannerAdUnitId = 'ca-app-pub-xxxxxxxxxxxxxxxx/xxxxxxxxxx';

  /// Interstitial ad unit ID.
  static const interstitialAdUnitId = 'ca-app-pub-xxxxxxxxxxxxxxxx/xxxxxxxxxx';

  /// Whether ads are enabled (disabled for Premium users).
  static bool adsEnabled = true;

  /// Interstitial frequency (show every N workouts).
  static const interstitialFrequency = 2;
}

/// AdMob service — manages ad lifecycle.
class AdMobService {
  static final AdMobService _instance = AdMobService._internal();
  factory AdMobService() => _instance;
  AdMobService._internal();

  bool _initialized = false;
  int _workoutCount = 0;

  /// Initialize AdMob SDK.
  Future<void> initialize() async {
    if (_initialized) return;

    // TODO: Uncomment for real AdMob integration
    // await MobileAds.instance.initialize();

    _initialized = true;
    debugPrint('[AdMob] Initialized (stub mode)');
  }

  /// Load a banner ad. Returns widget or null if not available.
  Widget? buildBannerAd() {
    if (!AdMobConfig.adsEnabled) return null;

    // TODO: Return real BannerAd widget
    // return BannerAd(
    //   adUnitId: AdMobConfig.bannerAdUnitId,
    //   size: AdSize.banner,
    //   request: const AdRequest(),
    //   listener: BannerAdListener(...),
    // )..load();

    // Stub: return empty container
    return const SizedBox.shrink();
  }

  /// Load an interstitial ad.
  Future<void> loadInterstitial() async {
    if (!AdMobConfig.adsEnabled) return;

    // TODO: Load real InterstitialAd
    debugPrint('[AdMob] Interstitial loaded (stub)');
  }

  /// Show interstitial ad if workout count matches frequency.
  Future<void> maybeShowInterstitial() async {
    if (!AdMobConfig.adsEnabled) return;

    _workoutCount++;
    if (_workoutCount % AdMobConfig.interstitialFrequency == 0) {
      // TODO: Show real interstitial
      debugPrint('[AdMob] Interstitial shown (stub) - workout #$_workoutCount');
    }
  }

  /// Track a completed workout (for interstitial frequency).
  void onWorkoutCompleted() {
    _workoutCount++;
  }

  /// Reset workout counter (e.g., on logout).
  void reset() {
    _workoutCount = 0;
  }

  /// Dispose resources.
  void dispose() {
    // TODO: Dispose real ad objects
    _initialized = false;
  }
}
