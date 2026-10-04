/// Weight unit conversion utilities.
library;

/// Convert kg to lbs.
double kgToLbs(double kg) => kg * 2.20462;

/// Convert lbs to kg.
double lbsToKg(double lbs) => lbs / 2.20462;

/// Format a weight value with the correct unit label.
String formatWeight(double weightKg, String unitSystem) {
  if (unitSystem == 'lbs') {
    return '${kgToLbs(weightKg).toStringAsFixed(1)} lbs';
  }
  return '${weightKg.toStringAsFixed(1)} kg';
}

/// Parse a weight input based on unit system (converts to kg internally).
double parseWeightToKg(String input, String unitSystem) {
  final value = double.tryParse(input) ?? 0;
  return unitSystem == 'lbs' ? lbsToKg(value) : value;
}
