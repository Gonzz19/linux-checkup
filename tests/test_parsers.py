import datetime as dt
import importlib.machinery
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_loader = importlib.machinery.SourceFileLoader(
    "linux_checkup", os.path.join(HERE, "..", "linux-checkup"))
_spec = importlib.util.spec_from_loader("linux_checkup", _loader)
lc = importlib.util.module_from_spec(_spec)
_loader.exec_module(lc)


class Distro(unittest.TestCase):
    def test_families(self):
        cases = {
            'ID=arch\n': "arch",
            'ID=endeavouros\nID_LIKE=arch\n': "arch",
            'ID=ubuntu\nID_LIKE=debian\n': "debian",
            'ID=linuxmint\nID_LIKE="ubuntu debian"\n': "debian",
            'ID=fedora\n': "other",
        }
        for text, family in cases.items():
            self.assertEqual(lc.distro_family(lc.parse_os_release(text)), family, text)


class Firewall(unittest.TestCase):
    def test_ufw_conf(self):
        self.assertTrue(lc.ufw_enabled("# comment\nENABLED=yes\nLOGLEVEL=low\n"))
        self.assertFalse(lc.ufw_enabled("ENABLED=no\n"))
        self.assertFalse(lc.ufw_enabled("#ENABLED=yes\n"))
        self.assertFalse(lc.ufw_enabled(None))


class Updates(unittest.TestCase):
    def test_pacman_log(self):
        log = ("[2026-11-01T10:00:00-0300] [PACMAN] starting full system upgrade\n"
               "[2026-11-01T10:01:00-0300] [ALPM] upgraded foo (1-1 -> 2-1)\n"
               "[2026-12-01T09:30:00-0300] [PACMAN] starting full system upgrade\n"
               "[2026-12-02T09:30:00-0300] [PACMAN] Running 'pacman -S bar'\n")
        last = lc.parse_pacman_last_upgrade(log)
        self.assertEqual((last.month, last.day, last.hour), (12, 1, 9))

    def test_pacman_log_old_format(self):
        last = lc.parse_pacman_last_upgrade(
            "[2019-03-04 12:30] [PACMAN] starting full system upgrade\n")
        self.assertEqual(last.year, 2019)

    def test_pacman_log_empty(self):
        self.assertIsNone(lc.parse_pacman_last_upgrade(""))
        self.assertIsNone(lc.parse_pacman_last_upgrade(None))

    def test_apt_history(self):
        new = ("Start-Date: 2026-12-03  08:00:00\nCommandline: apt install vim\n"
               "Install: vim:amd64 (2:9.1)\nEnd-Date: 2026-12-03  08:00:05\n\n"
               "Start-Date: 2026-11-20  10:00:00\nCommandline: apt upgrade\n"
               "Upgrade: openssl:amd64 (3.0.1, 3.0.2)\nEnd-Date: 2026-11-20  10:01:00\n")
        old = ("Start-Date: 2026-10-01  10:00:00\n"
               "Upgrade: curl:amd64 (8.0, 8.1)\nEnd-Date: 2026-10-01  10:01:00\n")
        last = lc.parse_apt_last_upgrade([new, old])
        self.assertEqual((last.month, last.day), (11, 20))  # installs don't count

    def test_apt_upgradable(self):
        text = ("Listing...\n"
                "openssl/noble-updates,noble-security 3.0.13-0ubuntu3.4 amd64 "
                "[upgradable from: 3.0.13-0ubuntu3.1]\n"
                "vim/noble-updates 2:9.1.0016-1ubuntu7.2 amd64 "
                "[upgradable from: 2:9.1.0016-1ubuntu7.1]\n")
        self.assertEqual(lc.count_apt_upgradable(text), (2, 1))


class Ssh(unittest.TestCase):
    def config(self, main, dropins=None):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "sshd_config.d"))
        for name, text in (dropins or {}).items():
            with open(os.path.join(d, "sshd_config.d", name), "w") as f:
                f.write(text)
        path = os.path.join(d, "sshd_config")
        with open(path, "w") as f:
            f.write(main)
        return lc.parse_sshd_config(path, base=d)[0]

    def test_defaults_allow_passwords(self):
        self.assertTrue(lc.ssh_password_login(self.config("Port 22\n")))

    def test_first_value_wins_through_include(self):
        values = self.config(
            "Include sshd_config.d/*.conf\nPasswordAuthentication yes\n",
            {"50-hardening.conf": "PasswordAuthentication no\n"})
        self.assertEqual(values["passwordauthentication"], "no")

    def test_match_block_is_ignored(self):
        values = self.config("PermitRootLogin no\nMatch User bob\n  PermitRootLogin yes\n")
        self.assertEqual(values["permitrootlogin"], "no")

    def test_pam_keyboard_interactive_counts_as_password(self):
        values = self.config("PasswordAuthentication no\nUsePAM yes\n")
        self.assertTrue(lc.ssh_password_login(values))
        values = self.config("PasswordAuthentication no\nUsePAM yes\n"
                             "KbdInteractiveAuthentication no\n")
        self.assertFalse(lc.ssh_password_login(values))

    def test_equals_syntax(self):
        values = self.config("PasswordAuthentication=no\nKbdInteractiveAuthentication=no\n")
        self.assertFalse(lc.ssh_password_login(values))


class Ports(unittest.TestCase):
    SS = (
        'tcp LISTEN 0 128 0.0.0.0:22 0.0.0.0:*\n'
        'tcp LISTEN 0 128 [::]:22 [::]:*\n'
        'tcp LISTEN 0 4096 127.0.0.53%lo:53 0.0.0.0:*\n'
        'tcp LISTEN 0 4096 [::1]:631 [::]:*\n'
        'udp UNCONN 0 0 *:5353 *:* users:(("avahi-daemon",pid=1,fd=12))\n'
        'tcp LISTEN 0 511 192.168.0.10:8080 0.0.0.0:* users:(("python3",pid=9,fd=3))\n'
        'tcp LISTEN 0 4096 [fe80::1%wlan0]:9000 [::]:*\n')

    def test_parse(self):
        sockets = lc.parse_ss(self.SS)
        self.assertEqual(len(sockets), 7)
        self.assertEqual(sockets[2]["addr"], "127.0.0.53")
        self.assertEqual(sockets[3]["addr"], "::1")
        self.assertEqual(sockets[5]["process"], "python3")
        self.assertEqual(sockets[6]["addr"], "fe80::1")

    def test_exposure(self):
        exposed = [s["port"] for s in lc.parse_ss(self.SS) if lc.is_exposed(s["addr"])]
        self.assertEqual(exposed, [22, 22, 5353, 8080, 9000])


class Docker(unittest.TestCase):
    def test_published_ports(self):
        text = ("web\t0.0.0.0:8080->80/tcp, [::]:8080->80/tcp\n"
                "db\t127.0.0.1:5432->5432/tcp\n"
                "old\t0.0.0.0:53->53/udp, :::53->53/udp\n"
                "worker\t\n")
        self.assertEqual(lc.parse_docker_ports(text),
                         [("web", 8080, "tcp"), ("old", 53, "udp")])


class Misc(unittest.TestCase):
    def test_parse_uint(self):
        self.assertEqual(lc.parse_uint("uint32 300"), 300)
        self.assertEqual(lc.parse_uint("uint32 0"), 0)
        self.assertIsNone(lc.parse_uint(None))

    def test_parse_time_is_aware(self):
        self.assertIsNotNone(lc.parse_time("2026-12-01 10:00:00").tzinfo)
        self.assertIsNone(lc.parse_time("yesterday"))


if __name__ == "__main__":
    unittest.main()
