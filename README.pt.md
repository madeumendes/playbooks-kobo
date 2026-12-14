# Play Books para o Kobo

Copia para um Kobo, por USB, os ficheiros EPUB e PDF que carregaste para o Google Play Books. Salta os livros que já estão no Kobo, os repetidos na tua biblioteca do Play Books e os que puseres numa lista de livros a não enviar.

[English version](README.md)

![A janela: a tua biblioteca do Play Books, as categorias e o que está no Kobo](docs/screenshot.png)

## O que faz, e o que não faz

- Trabalha com os livros que **tu carregaste** para o Play Books: os teus próprios ficheiros EPUB e PDF, sem DRM.
- Não trata os livros comprados no Google Play. Esses vêm com DRM da Adobe e precisam do Adobe Digital Editions; o programa salta-os.
- Nunca retira DRM e nunca apaga nada do Kobo. Os livros novos vão para uma pasta `Play Books` no Kobo.
- Só fala com o Google. A lista da tua biblioteca, a tua autorização e as tuas definições ficam no teu computador.

Os Kobo não conseguem ler o Play Books directamente, e a ligação da Kobo ao Google Drive só existe em alguns modelos (Forma, Sage, Elipsa, Elipsa 2E, Libra Colour, e Clara Colour ou Clara BW com a subscrição Kobo Stack). Este programa funciona com qualquer Kobo que apareça no computador como uma unidade USB.

## O que precisas

- **Python 3.10 ou mais recente.** O programa só usa a biblioteca padrão do Python, por isso não há nada para instalar com o pip. No Windows, instala o Python a partir de python.org e marca a opção "Add python.exe to PATH" durante a instalação.
- **Um Kobo** e o respectivo cabo USB.
- **Uma conta Google** com livros carregados no Play Books.

Foi testado no Windows 11 com um Kobo Clara 2E. No macOS e no Linux, procura o Kobo em `/Volumes`, `/media` e `/run/media`; deve funcionar, mas ainda não foi testado.

## Preparação (cerca de 15 minutos, uma vez)

### 1. Descarregar o programa

No GitHub, carrega em **Code > Download ZIP** e descomprime para uma pasta à tua escolha, ou clona o repositório com o git.

### 2. Criar a tua credencial do Google

A única forma de um programa ler a tua biblioteca do Play Books é a Books API do Google, e cada pessoa precisa da sua própria credencial. É gratuito e não pede cartão. A consola do Google pode mostrar estes menus em português.

1. Abre https://console.cloud.google.com/projectcreate, dá ao projecto o nome `playbooks-kobo` e carrega em **Create** (Criar).
2. Abre https://console.cloud.google.com/apis/library/books.googleapis.com, confirma que o projecto escolhido no topo da página é o `playbooks-kobo` e carrega em **Enable** (Activar).
3. Abre https://console.cloud.google.com/auth/overview e carrega em **Get started** (Começar):
   - Nome da app: `playbooks-kobo`. Email de apoio: o teu email.
   - Público (Audience): **External** (Externo).
   - Contacto: o teu email. Aceita a política e carrega em **Create** (Criar).
4. Abre **Audience** (https://console.cloud.google.com/auth/audience). Em **Test users**, carrega em **Add users**, escreve o email da conta Google que tem os teus livros e carrega em **Save** (Guardar).
5. Abre **Clients** (https://console.cloud.google.com/auth/clients) e carrega em **Create client**. Escolhe o tipo de aplicação **Desktop app** (aplicação para computador), dá-lhe o nome `playbooks-kobo`, carrega em **Create** e depois em **Download JSON**.
6. Guarda o ficheiro descarregado com o nome `client_secret.json` na pasta de dados do programa. Se a pasta não existir, cria-a:
   - Windows: `C:\Users\<o teu utilizador>\.playbooks-kobo\client_secret.json`
   - macOS e Linux: `~/.playbooks-kobo/client_secret.json`

Este ficheiro é uma chave da tua conta. Não o partilhes e não o ponhas em nenhum repositório.

**Porque é que renovas o acesso de 7 em 7 dias.** A app fica no modo de teste ("Testing") do Google, contigo como único utilizador de teste. Nesse modo, o Google anula a autorização 7 dias depois de a dares. Não tens de fazer nada todas as semanas: da próxima vez que enviares livros depois desses 7 dias, o programa pede-te para renovar, e isso é um clique no browser. Publicar a app ("Publish app" na página Audience) acabava com isto, mas em Dezembro de 2026 esse botão estava desactivado para apps pessoais como esta, por isso estes passos não contam com ele.

### 3. Autorizar o programa

Abre um terminal na pasta do programa e corre:

```
python playbooks_kobo.py autorizar
```

O browser abre uma página do Google. Escolhe a tua conta. O Google avisa que não verificou a app: carrega em **Continuar**, porque a app é tua. Na página seguinte, carrega outra vez em **Continuar** para dar acesso aos teus livros. Quando a página disser "Pronto.", fecha-a.

### 4. Língua e país (opcional)

O programa segue a língua (inglês ou português) e a região do teu computador. A Books API do Google precisa de saber o país. Se a região do computador não for o país da tua conta Google, ou se o programa der o erro 403, cria um ficheiro chamado `config.json` na pasta de dados:

```json
{"language": "pt", "country": "PT"}
```

`country` é o código de duas letras do país da tua conta Google, e `language` é `pt` ou `en`.

### 5. Ver o plano (não copia nada)

Liga o Kobo ao computador. Se o Kobo perguntar, carrega em **Ligar**. Depois corre:

```
python playbooks_kobo.py plano
```

Mostra quantos livros do teu Play Books já estão no Kobo, quantos faltam e quantos estão repetidos. A lista completa, livro a livro, fica guardada como `plan.csv` na pasta de dados. Abre no Excel, e a última coluna é o identificador de cada livro no Google.

### 6. Primeira sincronização

Escolhe como começar:

- `python playbooks_kobo.py sincronizar --inicio novos` não envia nada agora. A partir daí, envia só os livros que juntares ao Play Books.
- `python playbooks_kobo.py sincronizar --inicio todos` envia também os livros que estão no Play Books e faltam no Kobo. O Kobo tem de estar ligado, para o programa ver que livros já lá estão.

Quando acabar, ejecta o Kobo para ele importar os livros novos.

## No dia-a-dia

1. Junta os livros ao Play Books, como sempre.
2. Liga o Kobo ao computador.
3. Abre a janela com `python app_kobo.py` e carrega em **Enviar livros novos** (ou **Procurar livros novos**). Uma barra mostra cada livro a ser descarregado e copiado.
4. Ejecta o Kobo.

Se carregares no botão sem o Kobo ligado, os livros novos são descarregados na mesma e seguem da próxima vez que o ligares. Na linha de comandos, `python playbooks_kobo.py sincronizar` faz o mesmo que o botão, e `python playbooks_kobo.py estado` mostra o que já foi feito e que livros falharam.

### A janela

A janela abre no Microsoft Edge ou no Google Chrome como uma aplicação, sem as barras do browser; se não tiveres nenhum dos dois, abre no teu browser predefinido. Funciona só no teu computador (em `127.0.0.1`) e desliga o servidor local pouco depois de fechares a janela.

- **Biblioteca**: todos os livros do teu Play Books, com a capa e o estado de cada um: no Kobo, por enviar, só no Play Books, não enviar ou repetido. Podes procurar por título ou autor.
- **Categorias**: grupos de livros feitos por ti, na coluna da esquerda. Cada categoria tem um interruptor **Kobo**: desligado, nenhum livro dessa categoria vai para o Kobo, incluindo os que lá puseres mais tarde. O Google não deixa os programas lerem as estantes do Play Books, por isso as categorias vivem neste programa.
- **Seleccionar livros**: passa o rato por cima de uma capa e marca a caixa; com Shift e um clique seleccionas vários seguidos. A barra em baixo põe os livros seleccionados numa categoria (ou numa nova), tira-os da categoria aberta, ou marca-os para enviar ou não enviar.
- **Um livro**: passa o rato por cima de um livro para o enviar, enviar outra vez ou marcar como não enviar.
- **Língua**: EN ou PT, no canto superior direito.

Para pôr a janela no ambiente de trabalho do Windows, abre o PowerShell na pasta do programa e corre:

```powershell
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\Play Books para o Kobo.lnk"); $s.TargetPath = (Get-Command pythonw).Source; $s.Arguments = "`"$PWD\app_kobo.py`""; $s.WorkingDirectory = "$PWD"; $s.IconLocation = "$PWD\kobo.ico"; $s.Save()
```

## Livros que não queres no Kobo

Na janela, põe-nos numa categoria e desliga o interruptor **Kobo** dela, ou marca-os um a um como não enviar. Se a tua biblioteca tiver outra cópia de um destes livros, essa cópia também não é enviada.

Sem a janela, o ficheiro `exclude.txt`, na pasta de dados, faz o mesmo: um identificador do Google por linha, e o que vier depois de `#` é uma nota para ti. Podes copiar o identificador de cada livro da última coluna do `plan.csv`.

Um livro que já está no Kobo fica lá: o programa nunca apaga nada do Kobo.

## Como sabe que um livro já está no Kobo

Compara títulos e autores com a biblioteca do Kobo, lida a partir de uma cópia da base de dados do Kobo (o original nunca é alterado). Ignora acentos, pontuação, maiúsculas e extensões de ficheiro, e os autores têm de ter pelo menos um nome em comum. Um título que contém o outro só conta como o mesmo livro quando o título mais curto tem três ou mais palavras, ou quando o resto indica uma série com número, como em "Longmire 01 - The Cold Dish" e "The Cold Dish". Um título que só difere por um número, como "Wolf Hall 2" e "Wolf Hall", conta como outro livro, porque costuma ser uma sequela. O comando `plano` mostra as igualdades parciais para as confirmares.

## A pasta de dados

| Ficheiro | O que é |
|---|---|
| `client_secret.json` | A tua credencial do Google (passo 2). |
| `token.json` | A tua autorização (passo 3). |
| `config.json` | Língua e país (passo 4); o selector EN/PT da janela guarda aqui a língua. |
| `state.json` | Os livros já tratados e o que aconteceu a cada um. |
| `categories.json` | As tuas categorias, os livros de cada uma e o interruptor Kobo. |
| `exclude.txt` | Os livros marcados um a um como não enviar. |
| `covers/` | As capas dos livros, descarregadas uma vez para a janela. |
| `outbox/` | Livros descarregados à espera do Kobo. |
| `plan.csv` | O último plano, livro a livro. |
| `log.txt` | O que o programa fez em cada corrida. |

## Quando alguma coisa corre mal

- **"Acesso bloqueado" ou "não concluiu o processo de verificação da Google"** ao autorizar: a tua conta Google não é utilizadora de teste. Volta ao passo 2.4.
- **"A autorização do Google expirou ou foi retirada"**: corre outra vez `python playbooks_kobo.py autorizar`, ou carrega em OK quando a janela te pedir para renovar.
- **Erro 403**: define o país no `config.json` (passo 4).
- **O Kobo não é encontrado**: confirma que aparece como uma unidade no computador. Quando o ligas, o Kobo pergunta se queres ligá-lo; carrega em **Ligar**.
- **Um livro falhou**: `python playbooks_kobo.py estado` mostra as falhas. A sincronização seguinte volta a tentar cada livro que falhou, até três vezes.

## Retirar o acesso

Abre https://myaccount.google.com/connections, escolhe `playbooks-kobo` e retira-lhe o acesso. Para apagar tudo o que o programa guarda no teu computador, apaga a pasta de dados.

## Testes

```
python test_playbooks_kobo.py
```

## Licença

MIT. Vê o ficheiro [LICENSE](LICENSE).
