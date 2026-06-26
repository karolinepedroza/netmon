# NetMon

Indicador de rede na bandeja do sistema (system tray) para Linux/GNOME.

Mostra uma **bolinha colorida** com a velocidade de download em tempo real na barra ao lado do relógio.

## Cores

| Cor       | Significado            |
|-----------|------------------------|
| 🟢 Verde   | Internet OK            |
| 🟡 Amarelo | Sinal fraco (>80ms)    |
| 🔴 Vermelho| Sem internet           |

## Como funciona

- Lê os bytes de rede de `/proc/net/dev` a cada 1s
- Faz ping no `1.1.1.1`, `8.8.8.8` e `google.com` a cada 5s
- Gera um ícone PNG com uma bolinha colorida usando Pillow
- Exibe via `AyatanaAppIndicator3` na bandeja do sistema

## Requisitos

- Python 3
- `python3-gi` (pacote: `gir1.2-ayatanaappindicator3-0.1`)
- `Pillow` (`pip install Pillow` ou `python3-pil`)
- Extensão GNOME: `ubuntu-appindicators@ubuntu.com` (já vem no Ubuntu)

## Como usar

```bash
python3 netmon.py &
```

Para iniciar automaticamente no login, crie `~/.config/autostart/netmon.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=NetMon
Exec=nohup python3 /caminho/para/netmon.py >/dev/null 2>&1
Terminal=false
X-GNOME-Autostart-enabled=true
```

## Menu

Clique com botão direito no ícone para ver:
- Velocidade de Download
- Velocidade de Upload
- Status da conexão com latência

## Notas

- No **Wayland**, pode ser necessário sair e entrar novamente após o primeiro uso.
- O ícone é salvo em `~/.local/share/netmon/icon.png`.
