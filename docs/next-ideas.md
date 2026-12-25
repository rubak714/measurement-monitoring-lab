# Next ideas

In this order, because each one adds something the simulation cannot give.

1. **One real sensor.** An ESP32 with a temperature sensor that publishes to the same broker, next
   to an ordinary thermometer. It would bring real noise, real cables and real mistakes.
2. **A message when it matters.** Send new incidents to an email address or a chat.
3. **Encrypted MQTT.** Certificates for the broker and both gateways.
4. **Backup and restore.** Save the database every night, and practise bringing it back.
5. **Modbus over a serial line.** The same registers over RS-485 instead of a network cable.
6. **A control chart.** Follow the difference between both thermometers over weeks.
