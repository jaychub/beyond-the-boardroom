import unittest
from indexnow import BASE, sitemap, changed_urls
class Tests(unittest.TestCase):
    def test_changed(self):
        a,b=BASE,BASE+"research.html"
        self.assertEqual(changed_urls({a,b},{a,b},{"research.html"}),[b])
    def test_shared(self):
        a,b=BASE,BASE+"fr/"
        self.assertEqual(changed_urls({a,b},{a,b},{"assets/style.css"}),[a,b])
    def test_no_change(self):
        self.assertEqual(changed_urls({BASE},{BASE},{"README.md"}),[])
    def test_removed(self):
        self.assertEqual(changed_urls({BASE+"old.html"},set(),set()),[BASE+"old.html"])
    def test_scope(self):
        with self.assertRaises(ValueError):sitemap("<urlset><url><loc>https://example.org/</loc></url></urlset>")

    def test_legacy_sitemap(self):
        legacy='https://jaychub.github.io/beyond-the-boardroom/'
        self.assertEqual(sitemap('<urlset><url><loc>'+legacy+'</loc></url></urlset>',legacy),{legacy})

    def test_private_host_rejected(self):
        with self.assertRaises(ValueError):sitemap("<urlset><url><loc>https://intelligence.straneko.com/</loc></url></urlset>")
