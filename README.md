# SIMPanel

The development is just starting. The idea is to build an SMS gateway that can send and receive messages through an API.

Current setup is a SIM800L for cellular stuff, a Raspberry Pi Pico to control it and run the API logic, and an SD card module for storage.

## Wiring Diagram

```mermaid
block-beta
columns 1

block:SD_OUTER
  columns 1
  SD_TITLE[["SD Card Module"]]
  block:SD
      SD_CS["CS"]
      SD_SCK["SCK"]
      SD_MOSI["MOSI"]
      SD_MISO["MISO"]
      SD_VCC["VCC"]
      SD_GND["GND"]
  end
end

space

block:PICO_OUTER
  columns 1
  PICO_TITLE[["Raspberry PI PICO"]]
  block:groupA
      PICO_1["P1 UART0 TX"]
      PICO_2["P2 UART0 RX"]

      PICO_14["P14 SPI1 SCK"]
      PICO_15["P15 SPI1 TX"]
      PICO_16["P16 SPI1 RX"]
      PICO_17["P17 SPI1 CS"]
  end
  block:groupB
      PICO_40["P40 VBUS"]
      PICO_38["P38 GND"]
  end
end

space

block:SIM800L_OUTER
  columns 1
  SIM800L_TITLE[["SIM800L"]]
  block:SIM800L
      SIM_NET
      SIM_VCC
      SIM_RST
      SIM_RX["RX"]
      SIM_TX["TX"]
      SIM_GND
  end
end

PICO_1  --> SIM_RX
PICO_2  --> SIM_TX
PICO_38 --> SIM_GND
PICO_40 --> SIM_VCC

PICO_14 --> SD_SCK
PICO_15 --> SD_MOSI
PICO_16 --> SD_MISO
PICO_17 --> SD_CS
PICO_38 --> SD_GND
PICO_40 --> SD_VCC

style PICO_1  fill:purple
style PICO_2  fill:purple
style PICO_14 fill:hotpink
style PICO_15 fill:hotpink
style PICO_16 fill:hotpink
style PICO_17 fill:hotpink
style PICO_38 fill:black
style PICO_40 fill:firebrick

style SIM_NET fill:gold,color:black
style SIM_VCC fill:firebrick
style SIM_RST fill:silver,color:black
style SIM_RX  fill:lightskyblue,color:black
style SIM_TX  fill:mediumorchid
style SIM_GND fill:black

style SD_SCK  fill:mediumseagreen
style SD_MOSI fill:lightskyblue,color:black
style SD_MISO fill:mediumorchid
style SD_CS   fill:gold,color:black
style SD_GND  fill:black
style SD_VCC  fill:firebrick
```
