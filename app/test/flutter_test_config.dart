import 'dart:async';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

/// Golden images in this folder are rendered on macOS. Other hosts rasterise
/// the same widgets with small pixel differences, so the comparison would fail
/// there for reasons unrelated to the change under test.
///
/// On macOS goldens are compared as usual. Elsewhere (the Linux CI runner) the
/// pixel comparison is skipped; every other assertion in those tests still
/// runs. Regenerate with `flutter test --update-goldens` on macOS.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  if (!Platform.isMacOS) {
    goldenFileComparator = _SkipGoldenComparison();
  }
  await testMain();
}

class _SkipGoldenComparison extends GoldenFileComparator {
  @override
  Future<bool> compare(Uint8List imageBytes, Uri golden) async => true;

  @override
  Future<void> update(Uri golden, Uint8List imageBytes) async {}
}
