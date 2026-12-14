# Play Books para o Kobo

Copia para um Kobo, por USB, os ficheiros EPUB e PDF que carregaste para o Google Play Books. Deixa de fora os livros que já estão no Kobo (a não ser que peças um outra vez), os repetidos na tua biblioteca do Play Books e os que puseres numa lista de livros a não enviar.

[English version](README.md)

![A janela: a tua biblioteca do Play Books, as categorias e o que está no Kobo](docs/screenshot.png)

## O que faz, e o que não faz

- Funciona com os livros que **carregaste** para o Play Books: os teus próprios ficheiros EPUB e PDF, sem DRM.
- Os livros comprados no Google Play costumam vir com DRM da Adobe, que precisa do Adobe Digital Editions; o programa não envia livros com DRM.
- Nunca retira DRM e nunca apaga nada do Kobo. Os livros novos vão para uma pasta `Play Books` no Kobo.
- Só se liga ao Google. A lista da tua biblioteca, a tua autorização e as tuas definições ficam no teu computador.

Os Kobo não conseguem ler o Play Books directamente, e a ligação da Kobo ao Google Drive só existe em alguns modelos (Forma, Sage, Elipsa, Elipsa 2E, Libra Colour, e Clara Colour ou Clara BW com a subscrição Kobo Stack). Este programa funciona com qualquer Kobo que apareça no computador como uma unidade USB.

## O que precisas

- **Python 3.10 ou mais recente.** O programa só usa a biblioteca padrão do Python, por isso não há nada para instalar com o pip. No Windows, instala o Python a partir de python.org e marca a opção "Add python.exe to PATH" durante a instalação. No macOS e no Linux, o comando costuma ser `python3`: escreve-o sempre que este guia disser `python`.
- **Um Kobo** e o respectivo cabo USB.
- **Uma conta Google** com livros carregados no Play Books.

Foi usado no Windows 11 com um Kobo Clara 2E. No macOS e no Linux, procura o Kobo em `/Volumes`, `/media` e `/run/media`; os testes passam nos dois, mas ainda não foi usado lá com um Kobo a sério.

## Preparação inicial (cerca de 15 minutos)

### 1. Descarregar o programa

No GitHub, carrega em **Code > Download ZIP** e descomprime para uma pasta à tua escolha, ou clona o repositório com o git.

Alguns passos usam um terminal aberto nessa pasta:
- Windows: abre a pasta no Explorador de Ficheiros, escreve `cmd` na barra de endereço e carrega em Enter.
- macOS e Linux: abre o Terminal, escreve `cd ` (com um espaço), arrasta a pasta para a janela e carrega em Enter.

### 2. Criar a tua credencial do Google

A única forma de um programa ler a tua biblioteca do Play Books é a API Google Books, e cada pessoa precisa da sua própria credencial. É gratuito e não pede cartão de crédito. A consola do Google pode mostrar estes menus em português.

1. Abre https://console.cloud.google.com/projectcreate, dá ao projecto o nome `playbooks-kobo` e carrega em **Create** (Criar).
2. Abre https://console.cloud.google.com/apis/library/books.googleapis.com, confirma que o projecto escolhido no topo da página é o `playbooks-kobo` e carrega em **Enable** (Activar).
3. Abre https://console.cloud.google.com/auth/overview e carrega em **Get started** (Começar):
   - Nome da app: `playbooks-kobo`. Email de apoio: o teu email.
   - Público (Audience): **External** (Externo).
   - Contacto: o teu email. Aceita a política e carrega em **Create** (Criar).
4. Abre **Audience** (https://console.cloud.google.com/auth/audience). Em **Test users**, carrega em **Add users**, escreve o email da conta Google que tem os teus livros e carrega em **Save** (Guardar).
5. Abre **Clients** (https://console.cloud.google.com/auth/clients) e carrega em **Create client**. Escolhe o tipo de aplicação **Desktop app** (aplicação para computador), dá-lhe o nome `playbooks-kobo`, carrega em **Create** e depois em **Download JSON**.
6. Guarda o ficheiro descarregado com o nome `client_secret.json` na pasta de dados do programa:
   - Windows: `C:\Users\<o teu utilizador>\.playbooks-kobo\client_secret.json`
   - macOS e Linux: `~/.playbooks-kobo/client_secret.json` (`~` é a tua pasta pessoal)

   Se a pasta não existir, cria-a no terminal: `mkdir %USERPROFILE%\.playbooks-kobo` no Windows, `mkdir ~/.playbooks-kobo` no macOS e no Linux, onde uma pasta cujo nome começa por um ponto fica escondida.

Guarda este ficheiro só para ti, tal como o `token.json`, que o programa grava na mesma pasta no passo 3 e que dá acesso à tua biblioteca do Play Books. Não os partilhes e não os ponhas em nenhum repositório.

**Porque é que renovas o acesso de 7 em 7 dias.** A app fica no modo de teste ("Testing") do Google, contigo como único utilizador de teste. Nesse modo, o Google anula a autorização 7 dias depois de a dares. Não tens de fazer nada todas as semanas: da próxima vez que enviares livros depois desses 7 dias, o programa pede-te para renovar, e carregas duas vezes em **Continuar** no browser. Publicar a app ("Publish app" na página Audience) acabava com isto, mas em Dezembro de 2026 a consola manteve esse botão desactivado no projecto com que estes passos foram escritos, por isso não dependem dele.

### 3. Autorizar o programa

No terminal (passo 1), corre:

```
python playbooks_kobo.py autorizar
```

O browser abre uma página do Google. Escolhe a tua conta. O Google avisa que não verificou a app: carrega em **Continuar**, porque a app é tua. Na página seguinte, carrega outra vez em **Continuar** para dar acesso aos teus livros. Quando a página disser "Pronto.", fecha-a e confirma que o terminal diz "Autorização guardada."

### 4. Língua e país (opcional)

O programa usa a língua (inglês ou português) e a região do teu computador. A API Google Books precisa de saber o país. Se a região do computador não for o país da tua conta Google, ou se o programa der o erro 403, cria um ficheiro chamado `config.json` na pasta de dados:

```json
{"language": "pt", "country": "PT"}
```

`country` é o código de duas letras do país da tua conta Google, e `language` é `pt` ou `en`.

### 5. Ver o plano (não copia nada)

Liga o Kobo ao computador. Se o Kobo perguntar, carrega em **Ligar**. Depois corre:

```
python playbooks_kobo.py plano
```

Mostra quantos livros da tua biblioteca do Play Books já estão no Kobo, quantos faltam e quantos estão repetidos. A lista completa, livro a livro, fica guardada como `plan.csv` na pasta de dados. Podes abri-lo no Excel, e a última coluna é o identificador de cada livro no Google.

### 6. Primeira sincronização

Escolhe como começar:

- `python playbooks_kobo.py sincronizar --inicio novos` não envia nada agora. A partir daí, envia só os livros que juntares ao Play Books.
- `python playbooks_kobo.py sincronizar --inicio todos` envia também os livros que estão no Play Books e faltam no Kobo. O Kobo tem de estar ligado, para o programa ver que livros já lá estão.

Esta escolha faz-se uma vez: as sincronizações seguintes não levam `--inicio`. Quando acabar, ejecta o Kobo para ele importar os livros novos.

## No dia-a-dia

1. Junta os livros ao Play Books, como sempre.
2. Liga o Kobo ao computador.
3. Abre a janela com `python app_kobo.py` e carrega em **Enviar para o Kobo** (**Procurar livros novos** quando não há livros à espera). Em qualquer dos casos, o programa começa por perguntar ao Play Books se há livros novos; depois, uma barra mostra cada livro a ser descarregado e copiado.
4. Quando acabar, ejecta o Kobo.

Se carregares no botão sem o Kobo ligado, os livros novos são descarregados e ficam à espera; são copiados da próxima vez que carregares no botão com o Kobo ligado. Na linha de comandos, `python playbooks_kobo.py sincronizar` faz o mesmo que o botão, e `python playbooks_kobo.py estado` mostra o que já foi feito e que livros falharam.

### A janela

A janela abre no Microsoft Edge ou no Google Chrome como uma aplicação, sem as barras do browser; se não tiveres nenhum dos dois, abre no teu browser predefinido. Funciona só no teu computador (em `127.0.0.1`) e desliga o servidor local pouco depois de fechares a janela.

- **Biblioteca**: todos os livros da tua biblioteca do Play Books tal como estavam na última sincronização, com a capa e o estado de cada um: no Kobo, por enviar, só no Play Books, não enviar, repetido, falhou ou com DRM. Podes procurar por título ou autor.
- **Categorias**: grupos de livros que tu crias, na coluna da esquerda. Cada categoria tem um interruptor **Kobo**: desligado, nenhum livro dessa categoria vai para o Kobo, incluindo os que lá puseres mais tarde. O Google não deixa os programas lerem as estantes do Play Books, por isso as categorias ficam guardadas neste programa.
- **Seleccionar livros**: passa o rato por cima de uma capa e marca a caixa; com Shift e um clique seleccionas vários seguidos. Na barra em baixo, podes pôr os livros seleccionados numa categoria (ou numa nova), tirá-los da categoria aberta, ou marcá-los para enviar ou não enviar.
- **Um livro**: passa o rato por cima de um livro para veres o que o estado dele permite: enviar, enviar outra vez (já está no Kobo) ou marcar como não enviar. Um livro de uma categoria desligada não pode ser marcado para enviar.
- **Língua**: EN ou PT, no canto superior direito.

Marcar um livro para enviar põe-no na fila; é copiado da próxima vez que carregares em **Enviar para o Kobo**.

Para pôr a janela no ambiente de trabalho do Windows, abre o PowerShell na pasta do programa e corre:

```powershell
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Play Books para o Kobo.lnk"); $s.TargetPath = (Get-Command pythonw).Source; $s.Arguments = "`"$PWD\app_kobo.py`""; $s.WorkingDirectory = "$PWD"; $s.IconLocation = "$PWD\kobo.ico"; $s.Save()
```

## Livros que não queres no Kobo

Na janela, põe-nos numa categoria e desliga o interruptor **Kobo** dessa categoria, ou marca-os um a um como não enviar. Se o Play Books tiver duas cópias de um livro, o programa só envia uma e marca a outra como repetida: deixa de fora a cópia que não está marcada como repetida.

Sem a janela, o ficheiro `exclude.txt`, na pasta de dados, faz o mesmo: um identificador do Google por linha, e o que vier depois de `#` é uma nota para ti. Podes copiar o identificador de cada livro da última coluna do `plan.csv`.

Um livro que já está no Kobo fica lá: o programa nunca apaga nada do Kobo.

## Como o programa sabe que um livro já está no Kobo

Compara títulos e autores com a biblioteca do Kobo, lida a partir de uma cópia da base de dados do Kobo (o original nunca é alterado). Ignora acentos, pontuação, maiúsculas e extensões de ficheiro, e, quando os dois lados indicam autores, têm de ter pelo menos um nome em comum. Um título que contém o outro só conta como o mesmo livro quando os dois indicam autores e, além disso, o título mais curto tem três ou mais palavras ou o resto do título identifica uma série numerada, como em "Longmire 01 - The Cold Dish" e "The Cold Dish". Um título que só difere por um número, como "Wolf Hall 2" e "Wolf Hall", conta como outro livro, porque costuma ser uma sequela. O comando `plano` mostra as primeiras 15 correspondências parciais, e o `plan.csv` marca-as todas como `partial` na coluna da correspondência, para as confirmares.

## A pasta de dados

| Ficheiro | O que é |
|---|---|
| `client_secret.json` | A tua credencial do Google (passo 2). Guarda-a só para ti. |
| `token.json` | A tua autorização (passo 3). Guarda-a só para ti: dá acesso à tua biblioteca do Play Books. |
| `config.json` | Língua e país (passo 4); o selector EN/PT da janela guarda aqui a língua. |
| `state.json` | Os livros já tratados e o que aconteceu a cada um. |
| `categories.json` | As tuas categorias, os livros de cada uma e o interruptor Kobo. |
| `exclude.txt` | Os livros marcados um a um como não enviar. |
| `covers/` | As capas dos livros, descarregadas uma vez para a janela. |
| `outbox/` | Livros descarregados à espera do Kobo. |
| `plan.csv` | O último plano, livro a livro. |
| `log.txt` | O que o programa fez em cada execução. |

## Quando alguma coisa corre mal

- **"Acesso bloqueado" ou "não concluiu o processo de verificação da Google"** ao autorizar: a tua conta Google não está na lista de utilizadores de teste. Volta ao passo 2.4.
- **"A autorização do Google expirou ou foi retirada"**: corre outra vez `python playbooks_kobo.py autorizar`, ou carrega em **Renovar** quando a janela te pedir.
- **Erro 403**: confirma primeiro o país no `config.json` (passo 4).
- **O Kobo não é encontrado**: confirma que aparece como uma unidade no computador. Depois de ligares o cabo USB, carrega em **Ligar** no ecrã do Kobo.
- **Pouco espaço no Kobo**: o programa diz quanto precisa. Liberta espaço no Kobo, ou marca livros para não enviar, e carrega outra vez no botão.
- **Um livro falhou**: `python playbooks_kobo.py estado` mostra as falhas. Cada descarga que falhou volta a ser tentada nas sincronizações seguintes, até três tentativas ao todo; um livro para o qual o Google não dá ficheiro não volta a ser tentado.
- **"Não consigo ler o categories.json"**: o ficheiro ficou estragado ou foi editado à mão, e o programa não envia nada enquanto não o conseguir ler. Corrige o ficheiro. Se o apagares, perdes as categorias e os livros que elas deixavam de fora podem ser enviados: antes da sincronização seguinte, cria outra vez as categorias e desliga-as.

## Retirar o acesso

Abre https://myaccount.google.com/connections, escolhe `playbooks-kobo` e retira-lhe o acesso. Para apagar tudo o que o programa guarda no teu computador, apaga a pasta de dados.

## Testes

```
python test_playbooks_kobo.py
```

## Licença

MIT. Vê o ficheiro [LICENSE](LICENSE).
