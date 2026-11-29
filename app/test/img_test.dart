import 'package:flutter_test/flutter_test.dart';
import 'package:platform_app/img.dart';

void main() {
  const cdn = 'img.example.test';

  group('imgUrl', () {
    test('asks the pull zone for a width/quality variant', () {
      expect(
        imgUrl('https://img.example.test/covers/113/cover.jpg', 480, host: cdn),
        'https://img.example.test/covers/113/cover.jpg?width=480&quality=75',
      );
    });

    test('keeps the cache-busting version param', () {
      expect(
        imgUrl('https://img.example.test/covers/113/cover.jpg?v=17', 180, host: cdn),
        'https://img.example.test/covers/113/cover.jpg?v=17&width=180&quality=75',
      );
    });

    test('never double-sizes a url', () {
      const sized = 'https://img.example.test/covers/113/cover.jpg?width=960';
      expect(imgUrl(sized, 480, host: cdn), sized);
    });

    test('leaves other hosts untouched (google avatars, marketing site)', () {
      const avatar = 'https://lh3.googleusercontent.com/a/abc=s96-c';
      expect(imgUrl(avatar, 144, host: cdn), avatar);
    });

    test('does nothing while no pull zone is configured', () {
      const cover = 'https://img.example.test/covers/113/cover.jpg';
      expect(imgUrl(cover, 480, host: ''), cover);
    });

    test('returns empty for a missing cover', () {
      expect(imgUrl(null, 480), '');
      expect(imgUrl('', 480), '');
    });
  });
}
