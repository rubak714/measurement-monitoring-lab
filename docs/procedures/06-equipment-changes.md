# Add, remove or swap an instrument

## Before anything else

Take the instrument out of service, so that the change does not look like a fault:

```bash
./lab service HUM-01 out --by "your name" --reason "planned swap"
```

## Swap

1. Compare the label of the new device with the order: type, range, serial number.
2. Change the serial number in `config/equipment.yaml`.
3. Rebuild: `docker compose up -d --build`
4. `./lab check HUM-01` : step 4, identity, must be ok.
5. Write it down: `./lab log HUM-01 "Swapped, new serial number 420002" --kind swap --by "your name"`
6. Bring it back: `./lab service HUM-01 in --by "your name" --reason "swap finished, check ok"`

In this simulation the instrument reads the same file, so its serial number changes with the
register. With real hardware, step 4 is the moment when a mix-up is found.

## Add

Copy a block in `config/equipment.yaml`, give it a new id, port and serial number, and add its
curve to `true_value` in `src/measurelab/instruments.py`. Then continue with step 3 above. The
simulation needs a curve. The monitor and the gateway need nothing else.

## Remove

Take it out of service and leave it in the register. Old readings still belong to it.
