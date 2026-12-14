#!/bin/bash
exec /usr/bin/java \
	-Djava.util.logging.config.file=/etc/jitsi/jibri/logging.properties \
	-Dconfig.file=/etc/jitsi/jibri/jibri.conf \
	-jar /usr/share/jibri/jibri.jar
