# fingerprint/ and otium-lock on a real fprintd, with libfprint's virtual reader and the laptop's own Arch PAM files.
# Needs KVM, so it runs on the tower, not in CI: nix-build tests/fingerprint.nix
let
  # Reason: the same nixpkgs as platform's host/flake.lock, so the tower has most of it already
  pkgs = import (fetchTarball {
    url = "https://github.com/NixOS/nixpkgs/archive/278fc0985ac9e8660f513971a9192699f0b63dd1.tar.gz";
    sha256 = "sha256-UgwRsfGoNoMjKFOyAY/xWPsF2XcxUUAt54h///W4ceU=";
  }) { };
  SOCK = "/var/lib/fprint/virtual.sock";
  timedSudo = pkgs.writeScriptBin "timed-sudo" (builtins.readFile ./timed-sudo.sh);
in
pkgs.testers.runNixOSTest {
  name = "fingerprint";
  nodes.laptop = {
    services.fprintd.enable = true;
    # Reason: StateDirectory is the one place fprintd's sandbox lets it make the reader's socket
    systemd.services.fprintd.environment.FP_VIRTUAL_DEVICE = SOCK;
    security.polkit.enable = true;
    # Arch's files, as on the laptop; pam_systemd is the one module outside linux-pam's own directory
    security.pam.services.sudo.text = builtins.replaceStrings [ "pam_systemd.so" ] [
      "${pkgs.systemd}/lib/security/pam_systemd.so"
    ] (builtins.readFile ./arch-pam/sudo);
    security.pam.services.system-auth.text = builtins.readFile ./arch-pam/system-auth;
    programs.i3lock.enable = true;
    security.pam.services.i3lock.fprintAuth = false;
    services.openssh.enable = true;
    # Reason: fprintd lets only the active local session verify, and the lock runs in one on the laptop
    services.getty.autologinUser = "alice";
    users.users.alice = { isNormalUser = true; extraGroups = [ "wheel" ]; initialPassword = "pw"; };
    users.users.bob = { isNormalUser = true; extraGroups = [ "wheel" ]; initialPassword = "pw"; };
    environment.systemPackages = [
      pkgs.socat
      pkgs.xvfb
      timedSudo
      (pkgs.writeScriptBin "otium-lock" (builtins.readFile ../home/.local/bin/otium-lock))
    ];
  };

  testScript = ''
    SOCK = "${SOCK}"


    def send(command: str) -> None:
        """One command per connection, no newline: the reader reads to EOF. Its socket is up while fprintd has it open."""
        laptop.wait_until_succeeds(f"printf '{command}' | socat -u - UNIX-CONNECT:{SOCK}", timeout=30)


    def start(tag: str, password: str, user: str = "alice", tty: bool = True) -> None:
        flag = "" if tty else " --no-tty"
        laptop.succeed(f"su {user} -c 'timed-sudo {tag} {password}{flag}' > /dev/null 2>&1 &")


    def result(tag: str) -> tuple[int, int, str]:
        laptop.wait_for_file(f"/tmp/{tag}.rc")
        rc, ms = laptop.succeed(f"cat /tmp/{tag}.rc").split()
        return int(rc), int(ms), laptop.succeed(f"cat /tmp/{tag}.out").lower()


    def finger_opens_sudo(tag: str) -> None:
        start(tag, "nope")
        send("SCAN alice-finger")
        rc, _, said = result(tag)
        assert rc == 0, said


    def verify_pid() -> str:
        return laptop.wait_until_succeeds("pgrep -u alice -x fprintd-verify").strip()


    laptop.wait_for_unit("multi-user.target")
    laptop.succeed("PAM_FPRINTD=${pkgs.fprintd}/lib/security/pam_fprintd.so bash ${../fingerprint}/sudo-pam.sh")
    laptop.succeed("grep -q pam_fprintd /etc/pam.d/sudo")
    laptop.succeed("fprintd-enroll -f right-index-finger alice > /tmp/enroll.log 2>&1 &")
    laptop.wait_until_succeeds("pgrep -x fprintd-enroll")
    for _ in range(8):
        if laptop.execute("fprintd-list alice | grep -q right-index-finger")[0] == 0:
            break
        send("SCAN alice-finger")
        laptop.sleep(1)
    laptop.succeed("fprintd-list alice | grep -q right-index-finger")

    with subtest("a finger opens sudo, without the password"):
        finger_opens_sudo("finger")

    with subtest("a wrong finger goes on to the password, and costs no faillock strike"):
        for n in range(3):
            start(f"wrong{n}", "pw")
            send("SCAN someone-else")
            rc, _, said = result(f"wrong{n}")
            assert rc == 0 and "finger" in said, said
        laptop.succeed("[ $(${pkgs.pam}/bin/faillock --user alice | wc -l) -eq 2 ]")
        start("badpassword", "nope")
        rc, _, said = result("badpassword")
        assert rc != 0, said
        # Reason: sudo asks three times, and faillock may stop counting once it locks
        laptop.succeed("[ $(${pkgs.pam}/bin/faillock --user alice | wc -l) -gt 2 ]")
        laptop.succeed("${pkgs.pam}/bin/faillock --user alice --reset")

    with subtest("no finger: the password works after the 5 s wait"):
        start("wait", "pw")
        rc, ms, said = result("wait")
        assert rc == 0 and 5000 <= ms < 10000, (ms, said)

    with subtest("no terminal (cron, a service, the OpenClaw node): no finger asked, the password at once"):
        start("notty", "pw", tty=False)
        rc, ms, said = result("notty")
        assert rc == 0 and ms < 3000 and "finger" not in said, (ms, said)

    with subtest("someone without prints gets the password at once"):
        start("bob", "pw", "bob")
        rc, ms, said = result("bob")
        assert rc == 0 and ms < 3000 and "finger" not in said, (ms, said)

    with subtest("lid closed: no finger asked; lid open again: the finger works"):
        laptop.succeed("mount -t tmpfs none /proc/acpi && mkdir -p /proc/acpi/button/lid/LID0")
        laptop.succeed("echo 'state:      closed' > /proc/acpi/button/lid/LID0/state")
        start("lid", "pw")
        rc, ms, said = result("lid")
        assert rc == 0 and ms < 3000 and "finger" not in said, (ms, said)
        laptop.succeed("echo 'state:      open' > /proc/acpi/button/lid/LID0/state")
        finger_opens_sudo("lidopen")
        laptop.succeed("umount /proc/acpi")

    with subtest("over ssh, even in a terminal: no finger asked"):
        laptop.succeed("ssh-keygen -q -t ed25519 -N ''' -f /root/.ssh/id")
        laptop.succeed("install -d -o alice -m 700 /home/alice/.ssh && install -o alice -m 600 /root/.ssh/id.pub /home/alice/.ssh/authorized_keys")
        laptop.succeed("ssh -i /root/.ssh/id -o StrictHostKeyChecking=no alice@127.0.0.1 timed-sudo ssh pw")
        rc, ms, said = result("ssh")
        assert rc == 0 and ms < 3000 and "finger" not in said, (ms, said)

    with subtest("the lock: a wrong finger keeps it, the right one opens it and leaves nothing behind"):
        laptop.wait_until_succeeds("pgrep -u alice -x bash")
        laptop.send_chars("Xvfb :1 -nolisten tcp > /dev/null 2>&1 &\n")
        laptop.wait_for_file("/tmp/.X11-unix/X1")
        laptop.send_chars("DISPLAY=:1 otium-lock; touch /tmp/unlocked1\n")
        laptop.wait_until_succeeds("pgrep -u alice -x i3lock")
        first = verify_pid()
        send("SCAN someone-else")
        laptop.wait_until_succeeds(f"pgrep -u alice -x fprintd-verify | grep -vx {first}")
        laptop.succeed("pgrep -u alice -x i3lock")
        send("SCAN alice-finger")
        laptop.wait_for_file("/tmp/unlocked1")
        laptop.wait_until_fails("pgrep -u alice -x 'fprintd-verify|i3lock'", timeout=5)

    with subtest("the lock: after a password unlock the reader is free for sudo"):
        laptop.send_chars("DISPLAY=:1 otium-lock; touch /tmp/unlocked2\n")
        verify_pid()
        laptop.succeed("pkill -u alice -x i3lock")
        laptop.wait_for_file("/tmp/unlocked2")
        laptop.wait_until_fails("pgrep -u alice -x fprintd-verify", timeout=5)
        finger_opens_sudo("afterlock")

    with subtest("the lock: after a reader error the finger comes back by itself"):
        laptop.send_chars("DISPLAY=:1 otium-lock; touch /tmp/unlocked3\n")
        first = verify_pid()
        # what a reader run hot or a suspend does to a running verify
        send("ERROR 0")
        laptop.wait_until_succeeds(f"pgrep -u alice -x fprintd-verify | grep -vx {first}", timeout=15)
        laptop.succeed("pgrep -u alice -x i3lock")
        send("SCAN alice-finger")
        laptop.wait_for_file("/tmp/unlocked3")

    with subtest("the lock: a forced unlock (xss-lock TERMs the locker) takes i3lock and the watcher along"):
        laptop.send_chars("DISPLAY=:1 otium-lock; touch /tmp/unlocked4\n")
        verify_pid()
        # Reason: the script runs as bash, like its watcher subshell; i3lock's parent is the script itself
        laptop.succeed("kill -TERM $(ps -o ppid= -p $(pgrep -u alice -x i3lock))")
        laptop.wait_for_file("/tmp/unlocked4")
        laptop.wait_until_fails("pgrep -u alice -x 'fprintd-verify|i3lock'", timeout=5)

    with subtest("Ctrl-C at the finger skips to the password, and the reader is free after"):
        laptop.send_chars("sudo -k; sudo true && touch /tmp/ctrlc\n")
        send("FINGER 0")
        laptop.send_key("ctrl-c")
        # Reason: the reader's socket takes commands only while someone holds it
        laptop.wait_until_fails(f"printf 'FINGER 0' | socat -u - UNIX-CONNECT:{SOCK}", timeout=3)
        laptop.succeed("pgrep -x sudo")
        laptop.send_chars("pw\n")
        laptop.wait_for_file("/tmp/ctrlc")
        finger_opens_sudo("afterctrlc")
  '';
}
