"""Offline regression tests for crawl-rate and timing-report persistence."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


CRAWLER_SCRIPT = Path(__file__).resolve().parents[1] / 'crawler' / 'crawler.py'


def load_runtime():
    spec = importlib.util.spec_from_file_location('didadex_timing_test', CRAWLER_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Crawler-Skript nicht importierbar: {CRAWLER_SCRIPT}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module._apply_runtime_config({
        'mode': 'TEST', 'run_name': 'timing_test',
        'crawl_rate_interval_seconds': 60,
        'profile': {'runtime_minutes': 5, 'max_pages': 20, 'max_depth': 3,
                    'workers': 1, 'max_per_host': 20, 'max_queue': 50},
        'seed_pages': 2, 'SITEMAPS_AKTIV': False,
    })
    module.SEEDS = []
    module.ALLOWED_HOSTS = {'a.test'}
    module.HOST_TO_SOURCE = {'a.test': 'A'}
    module.SOURCES = {'A': {'hosts': ['a.test'], 'seeds': []}}
    return module


class CrawlTimingTests(unittest.TestCase):
    def setUp(self):
        self.runtime = load_runtime()
        self.temp = tempfile.TemporaryDirectory()
        self.run = Path(self.temp.name)
        self.crawler = self.runtime.TeachingCrawler(self.run)

    def tearDown(self):
        self.crawler.close()
        self.temp.cleanup()

    def _sample(self, elapsed, outcome, response_bytes, indexed_bytes, **phases):
        values = {
            'robots_seconds': 0.0, 'wait_seconds': 0.0, 'read_seconds': 0.0,
            'process_seconds': 0.0, 'write_seconds': 0.0, 'other_seconds': 0.0,
        }
        values.update(phases)
        with self.crawler.lock:
            self.crawler.db.execute('''INSERT INTO crawl_timing_samples (
                session_id,completed_at,elapsed_seconds,url,host,kind,depth,outcome,reason,
                response_bytes,indexed_bytes,robots_seconds,wait_seconds,read_seconds,
                process_seconds,write_seconds,other_seconds,total_seconds)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (self.crawler.timing_session_id, '2026-11-13T00:00:00+00:00', elapsed,
                 f'https://a.test/{elapsed}', 'a.test', 'html', 0, outcome, '',
                 response_bytes, indexed_bytes, values['robots_seconds'], values['wait_seconds'],
                 values['read_seconds'], values['process_seconds'], values['write_seconds'],
                 values['other_seconds'], sum(values.values())))
            self.crawler.db.execute('''UPDATE crawl_timing_sessions
                SET ended_elapsed_seconds=? WHERE session_id=?''',
                (120, self.crawler.timing_session_id))
            self.crawler.db.commit()
        self.crawler._timing_session_closed = True

    def test_report_records_rate_extrema_and_measured_phase(self):
        mib = 1024 ** 2
        self._sample(10, 'done', mib, mib // 2, read_seconds=12, write_seconds=1)
        self._sample(20, 'done', mib, mib // 2, read_seconds=10, write_seconds=1)
        self._sample(70, 'blocked', 0, 0, robots_seconds=16)

        report = self.crawler.write_timing_report()

        self.assertEqual(len(report['intervals']), 2)
        self.assertEqual(report['fastest_url_rate_interval']['interval_start_seconds'], 0.0)
        self.assertEqual(report['slowest_url_rate_interval']['interval_start_seconds'], 60.0)
        self.assertEqual(report['slowest_url_rate_interval']['dominant_measured_phase']['key'],
                         'robots_seconds')
        self.assertGreater(report['fastest_corpus_rate_interval']['corpus_mib_per_hour'], 0)
        self.assertTrue((self.run / 'crawl_performance.json').is_file())
        self.assertTrue((self.run / 'crawl_performance.tsv').is_file())
        saved = json.loads((self.run / 'crawl_performance.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['overall']['completed_urls'], 3)

    def test_live_status_contains_a_rolling_rate(self):
        self._sample(1, 'done', 4096, 2048, read_seconds=.2)
        self.crawler.write_live_status(force=True)

        live = json.loads((self.run / 'crawler_live.json').read_text(encoding='utf-8'))
        self.assertIn('crawl_rate', live)
        self.assertIn('urls_per_hour', live['crawl_rate'])
        self.assertIn('dominant_measured_phase', live['crawl_rate'])

    def test_completed_work_item_persists_download_timing(self):
        self.runtime.DOWNLOAD_DELAY_SECONDS = 0

        class Response:
            status_code = 200
            headers = {'Content-Type': 'text/html'}

            def iter_content(self, _size):
                yield b'<html>test</html>'

            def close(self):
                pass

        class Session:
            def get(self, _url, **_kwargs):
                return Response()

        self.crawler.session = lambda: Session()
        self.crawler.robots_allow = lambda _url: (True, 0)
        self.crawler.handle_html = lambda *_args, **_kwargs: None
        self.crawler._process_item(
            ('https://a.test/lesson', 'html', 0, 0, '', '', 0),
            'https://a.test/lesson',
        )
        self.crawler.timing_report()

        row = self.crawler.db.execute('''SELECT outcome,response_bytes,read_seconds,total_seconds
            FROM crawl_timing_samples WHERE session_id=?''',
            (self.crawler.timing_session_id,)).fetchone()
        self.assertEqual(row[0], 'done')
        self.assertEqual(row[1], len(b'<html>test</html>'))
        self.assertGreaterEqual(row[2], 0)
        self.assertGreaterEqual(row[3], row[2])


if __name__ == '__main__':
    unittest.main()
