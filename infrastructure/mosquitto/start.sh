#!/bin/sh
# Build the password file from the environment, then start the broker.
set -eu
cd /mosquitto/data
rm -f passwords
touch passwords
mosquitto_passwd -b passwords gateway-a "$GATEWAY_A_PASSWORD"
mosquitto_passwd -b passwords gateway-b "$GATEWAY_B_PASSWORD"
mosquitto_passwd -b passwords monitor "$MONITOR_PASSWORD"
cp /config/acl acl
chown mosquitto:mosquitto passwords acl
chmod 600 passwords acl
exec mosquitto -c /config/mosquitto.conf
