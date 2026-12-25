# Zordon Temas (tema-trimui)

App **Zordon Temas** e repositorio oficial de temas para **Trimui Smart Pro (CrossMix / Stock OS)**.

Creditos: **Desenvolvido por Rhuan Felipe** (`ig: @rhuanfelipee`).

## Como instalar o app no Trimui

1. Copie a pasta `Apps/TemasTrimui` para `/mnt/SDCARD/Apps/TemasTrimui`.
2. Abra **Apps -> Zordon Temas** no Trimui Smart Pro.
3. O app consulta automaticamente este repositorio (via Wi-Fi) para baixar novos temas e atualizacoes.

## Como usar os temas (importante)

Gerencie **tudo diretamente pelo app `Zordon Temas`** para evitar conflitos entre temas:

- **Baixar / Instalar:** abra o tema desejado e pressione **`[A] Baixar tema`**. O app instala e **ja ativa automaticamente** o visual completo (`MainUI`, barra superior, fonte, musica, `Best/`/`Selecionados`, fundos e icones de todos os consoles).
- **Ativar outro tema ja baixado:** abra o tema com selo **`BAIXADO`** e pressione **`[A] Ativar tema`**. A troca e instantanea e nao apaga os outros temas.
- **Atualizar um tema:** quando houver nova versao, o card exibe o selo **`ATUALIZAR`**. Abra o tema e pressione **`[A] Atualizar agora`** — faca as atualizacoes sempre pelo app.
- **Reinstalar / Reparar:** em um tema baixado, pressione **`[X] Reinstalar`**.
- **Desativar sem desinstalar:** em um tema com selo **`ATIVO`**, pressione **`[A] Desativar tema`**. O tema continua salvo no cartao para reativar depois, e o app restaura `MainUI`, `Best/`, fundos e icones para o padrao (`CrossMix - OS` / `Default`).
- **Usar temas padrao do Trimui:** **sempre desative primeiro o tema pelo app `Zordon Temas`** (`[A] Desativar tema`). Trocar apenas em *Configuracoes -> Temas* sem desativar antes pode deixar fundos, icones ou `Best/` do tema anterior misturados.
- **Remover:** se quiser liberar espaco no cartao, abra o tema e pressione **`[Y] Remover`**.

## Temas disponiveis

- **Assassins Creed - Irmandade** (`v1.0.7`, `22.33 MB`)
  - Tipografia: Cinzel (Google Fonts, SIL Open Font License).
  - Musica de fundo: "Crusade" by Kevin MacLeod (incompetech.com) — CC-BY 4.0.
  - Destaques: adaga sutil na aba selecionada e nas linhas de jogos, popup de desligar/confirmar customizado, icones de Configuracoes dourados e **Connor** em `Selecionados`.
- **Super Mario - Reino do Cogumelo** (`v1.1.8`, `6.41 MB`)
  - Tipografia: Concert One (Google Fonts, SIL Open Font License).
  - Musica de fundo: melodia chiptune 8-bit estilo classico NES (`44.1 kHz / 128 kbps CBR / ID3v2.3`).
  - Destaques: artes oficiais Nintendo, cogumelo sutil na aba selecionada e nas linhas de jogos, popup de desligar/confirmar customizado, icones de Configuracoes vermelhos e **Luigi** em `Selecionados`.

## Como adicionar ou atualizar um tema no repositorio

1. Coloque o `.zip` compacto (com `asset_map.json`) em `themes/<id>.zip`.
2. Coloque a miniatura (`512x288` JPG) em `previews/<id>.jpg`.
3. Atualize o `catalog.json` com `version`, `size_mb`, `sha256`, `description` e `notes`.
4. Quem ja tiver o tema baixado vera o selo **`ATUALIZAR`** no app.
