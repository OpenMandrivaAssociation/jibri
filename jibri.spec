# Matches the Jitsi Meet stable set stable/jitsi-meet_11509.
# jibri c238ad7 (git describe v8.0-245-gc238ad7).
#
# The Maven repository is vendored. ABF has no network. It includes the
# *.MBI lifecycle plugins from /usr/share/maven/toolchain.
# The browser is Helium, via jibri-helium.patch. Google Chrome is not used.

Name:		jibri
Version:	8.0.245
Release:	1
Summary:	Jitsi Meet recording and streaming
License:	Apache-2.0
Group:		System/Servers
URL:		https://github.com/jitsi/jibri
Source0:	jibri-%{version}.tar.gz
Source1:	jibri-maven-repo-%{version}.tar.zst
Source2:	jibri.service
Source3:	jibri-xorg.service
Source4:	jibri-icewm.service
Source5:	jibri-launch.sh
Source6:	jibri-prepare-home
Source7:	jibri-finalize
Source8:	jibri-graceful-shutdown.sh
Source9:	jibri-reload.sh
Source10:	jibri.conf
Source11:	jibri-snd-aloop.conf
Source12:	jibri-xvfb
Patch0:	jibri-helium.patch
BuildArch:	noarch
BuildRequires:	jdk-current
BuildRequires:	maven
BuildRequires:	unzip
BuildRequires:	zstd
Requires:	java-headless >= 17
Requires:	ffmpeg
Requires:	curl
Requires:	alsa-utils
Requires:	icewm
Requires:	xlibre-xvfb
Requires:	xrandr
Requires:	helium
Requires:	helium-chromedriver

%description
Jibri joins a Jitsi Meet conference and records it, or streams it to an
RTMP URL. One Jibri handles one meeting at a time. It is a separate
package from jitsi-meet and is usually installed on its own host.

The browser is Helium, with the chromedriver built from that same
browser. Configure XMPP under /etc/jitsi/jibri/jibri.conf. An example
is /usr/share/jibri/example_xmpp_envs.conf. The service is not started
from rpm.

The screen is Xvfb at 1920x1080, which matches the default ffmpeg
resolution. Xvfb advertises 1280x1024 until a mode is added, and the
package adds 1920x1080 when the screen starts. XLibre does not have an
installable dummy video driver. The framebuffer cannot grow after
start, so tile layouts are not available.

Audio capture uses the snd-aloop kernel module. The package loads it
when it can, and installs a modules-load.d snippet for the next boot.

%prep
%autosetup -p1 -n jibri-%{version}
mkdir -p m2
zstd -dc %{SOURCE1} | tar -C m2 -xf -
# Drop resolver tracking. Those files name the repository URLs of the
# machine that filled the cache, and Maven 3.10 refuses a jar whose
# repository id is not in this build. The cache is complete.
find m2 -name '_remote.repositories' -delete
find m2 -name '*.lastUpdated' -delete

%build
set -o pipefail
# Ignore the host settings. The vendored repository already contains the
# *.MBI lifecycle plugins, and offline mode does not consult file:// repos.
cat > settings.xml << 'EOF'
<settings>
  <interactiveMode>false</interactiveMode>
  <offline>true</offline>
  <mirrors>
    <mirror>
      <id>maven-default-http-blocker</id>
      <mirrorOf>external:http:*</mirrorOf>
      <name>Block accidental http</name>
      <url>http://0.0.0.0/</url>
      <blocked>true</blocked>
    </mirror>
  </mirrors>
</settings>
EOF
printf '<settings></settings>\n' > global-settings.xml
export MAVEN_OPTS="-Xmx4g"
MVNFLAGS="-o -B -s $PWD/settings.xml -gs $PWD/global-settings.xml -Dmaven.repo.local=$PWD/m2 -DskipTests -Dcheckstyle.skip=true -Dexec.skip=true"
mvn $MVNFLAGS package
set -- target/jibri-*-jar-with-dependencies.jar
if [ "$#" -ne 1 ] || [ ! -s "$1" ]; then
	echo "expected one jibri jar with dependencies" >&2
	exit 1
fi
unzip -p "$1" reference.conf | grep -q '/usr/bin/helium'

%install
install -d %{buildroot}%{_datadir}/jibri
install -m 0755 %{SOURCE5} %{buildroot}%{_datadir}/jibri/jibri-launch.sh
install -m 0755 %{SOURCE8} %{buildroot}%{_datadir}/jibri/jibri-graceful-shutdown.sh
install -m 0755 %{SOURCE9} %{buildroot}%{_datadir}/jibri/jibri-reload.sh
install -m 0644 target/jibri-*-jar-with-dependencies.jar \
	%{buildroot}%{_datadir}/jibri/jibri.jar
install -m 0644 resources/debian-package/etc/jitsi/jibri/asoundrc \
	%{buildroot}%{_datadir}/jibri/asoundrc
install -m 0644 resources/debian-package/etc/jitsi/jibri/icewm.preferences \
	%{buildroot}%{_datadir}/jibri/icewm.preferences
install -m 0644 doc/example_xmpp_envs.conf \
	%{buildroot}%{_datadir}/jibri/example_xmpp_envs.conf

install -D -m 0755 %{SOURCE6} %{buildroot}%{_libexecdir}/jibri-prepare-home
install -D -m 0755 %{SOURCE7} %{buildroot}%{_libexecdir}/jibri-finalize
install -D -m 0755 %{SOURCE12} %{buildroot}%{_libexecdir}/jibri-xvfb
install -D -m 0644 %{SOURCE2} %{buildroot}%{_unitdir}/jibri.service
install -D -m 0644 %{SOURCE3} %{buildroot}%{_unitdir}/jibri-xorg.service
install -D -m 0644 %{SOURCE4} %{buildroot}%{_unitdir}/jibri-icewm.service
install -D -m 0644 %{SOURCE11} %{buildroot}%{_prefix}/lib/modules-load.d/jibri-snd-aloop.conf

install -d %{buildroot}%{_sysconfdir}/jitsi/jibri
install -m 0644 lib/logging.properties \
	%{buildroot}%{_sysconfdir}/jitsi/jibri/logging.properties
install -m 0640 %{SOURCE10} %{buildroot}%{_sysconfdir}/jitsi/jibri/jibri.conf

mkdir -p %{buildroot}%{_sysusersdir}
cat > %{buildroot}%{_sysusersdir}/jibri.conf << 'EOF'
g jitsi -
u jibri - "Jibri" /var/lib/jibri /sbin/nologin
m jibri jitsi
m jibri audio
m jibri video
EOF

install -d %{buildroot}%{_localstatedir}/log/jitsi/jibri
install -d %{buildroot}%{_localstatedir}/lib/jibri/recordings

%post
if [ -x /usr/bin/systemd-sysusers ]; then
	systemd-sysusers %{_sysusersdir}/jibri.conf || :
fi
chown jibri:jitsi %{_localstatedir}/log/jitsi/jibri || :
chown jibri:jibri %{_localstatedir}/lib/jibri %{_localstatedir}/lib/jibri/recordings || :
modprobe snd-aloop 2>/dev/null || :
echo "Edit /etc/jitsi/jibri/jibri.conf, then systemctl enable --now jibri" >&2

%files
%doc README.md
%license LICENSE
%{_datadir}/jibri
%{_libexecdir}/jibri-prepare-home
%{_libexecdir}/jibri-finalize
%{_libexecdir}/jibri-xvfb
%{_unitdir}/jibri.service
%{_unitdir}/jibri-xorg.service
%{_unitdir}/jibri-icewm.service
%{_prefix}/lib/modules-load.d/jibri-snd-aloop.conf
%{_sysusersdir}/jibri.conf
%dir %{_sysconfdir}/jitsi
%dir %attr(0750,root,jitsi) %{_sysconfdir}/jitsi/jibri
%config(noreplace) %attr(0640,root,jitsi) %{_sysconfdir}/jitsi/jibri/jibri.conf
%config(noreplace) %{_sysconfdir}/jitsi/jibri/logging.properties
%dir %attr(0775,root,jitsi) %{_localstatedir}/log/jitsi
%dir %attr(0770,jibri,jitsi) %{_localstatedir}/log/jitsi/jibri
%dir %attr(0750,jibri,jibri) %{_localstatedir}/lib/jibri
%dir %attr(0750,jibri,jibri) %{_localstatedir}/lib/jibri/recordings
