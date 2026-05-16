import socket
from bs4 import BeautifulSoup

#1. definir host e porta a pegar
host = "info.cern.ch"
port = 80

inicio = "/hypertext/WWW/TheProject.html"
fila = [inicio] #fila de endereços a serem visitados
visitados = set() #fila de endereços JÁ visitados. set para evitar duplicatas

paginas_visitadas = 0
limite = 200

#criando meu log

caminho_log = "crawlerCernLog.txt"

with open(file=caminho_log, mode='w') as file:
    file.write("Log do Web Crawler usado no DNS info.cern.ch:\n\n")

    #criando o loop de entrada de links e etc
    while fila:
        link_atual = fila.pop(0)

        if link_atual in visitados: #checando se esta página já não foi tratada pelo Crawler
            continue
    
        visitados.add(link_atual)
        paginas_visitadas += 1

        if(paginas_visitadas == limite):
            print("Limite de páginas atingido. O WebCrawler irá parar a execução forçadamente. Atualizando o log e finalizando...")
            break

        print(f"Acessando {link_atual}...")

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socketTCP: #abrindo o socket TCP para conectar no http. O "with ... as" fecha o socket automaticamente ao final do processo
                request = f"GET {link_atual} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n" #obs: esse connection close serve para parar o Keep Alive, se não o Crawler demoraria MUITO para processar tudo pelo HTTP achar que eu quero continuar na página
                socketTCP.connect((host, port))
                socketTCP.sendall(request.encode()) #enviando requisição p/ http

                response = b""
                while True:
                    data = socketTCP.recv(1024)
                    if not data:
                        break
                    response += data

                resposta = response.decode("utf-8")

                #Tratando a resposta e separando-a em partes
                partes = resposta.split('\r\n\r\n', 1) #o parâmetro de quebra é o indicativo de fim de cabeçalho do http. Fiz apenas 1 quebra pq o comum é cabeçalho > corpo

                #tratando as partes
                if len(partes) >= 2: #sempre acontece quando o codigo é 200. ou seja, ok
                    cabecalho = partes[0]
                    corpo = partes[1]
                else: #caso o codigo nao seja 200, pode nao haver corpo 
                    cabecalho = partes[0]
                    corpo = ""

                #Tratando o cabeçalho
                pegaLinhaCabecalho = cabecalho.split("\r\n")
                if pegaLinhaCabecalho:
                    primeiraLinha = pegaLinhaCabecalho[0]
                    pegaElemento = primeiraLinha.split(" ", 2) #HTTP/1.1 > < 200 > < OK
                    if len(pegaElemento) >= 3:
                        versaoDoHTTP = pegaElemento[0]
                        statusDaPagina = pegaElemento[1]
                        statusEmMensagem = pegaElemento[2]

                        #Agora preciso colocar essas informações do cabeçalho no meu arquivo caminho_log, ou melhor, file
                        file.write(f"Link: {link_atual}\nStatus: {statusDaPagina} {statusEmMensagem}\n")

                        if (statusDaPagina == "301"):
                            
                            """
                            file.write("\n\n")
                            file.write(cabecalho)
                            file.write("\n\n")
                            """

                            #Vamos procurar a linha que começa com "location" no cabeçalho
                            novoLink = None
                            for linha in pegaLinhaCabecalho:
                                if linha.lower().startswith("location:"): #diferentes servidores podem vir com "location:"" ou "Location: " ou até mesmo "location: ". O do professor é "Location: ", mas a documentação do http diz "location: " por exemplo. 
                                    novoLink = linha.split(":", 1)[1].strip()
                                    break

                            if novoLink:
                                file.write(f"O endereco {link_atual} foi movido permanentemente para {novoLink}\n")
                                if novoLink.startswith("/hypertext/") and novoLink not in visitados:
                                    fila.append(novoLink)
                                elif host in novoLink and novoLink not in visitados: #isso aqui é caso venha o link inteiro junto, tipo http://info.cern.ch/hypertext/WWW/TheProject.html. Essa parte vai cortar isso pra /hypertext/WWW/TheProject.html, por exemplo
                                    novoLinkTratado = novoLink.split(host)[-1]
                                    fila.append(novoLinkTratado)
                            

                        file.write("\n")
                            

                #Tratando o corpo e achando outros links com o Beautiful Soup obaaa
                soup = BeautifulSoup(corpo, 'html.parser')
                links = soup.find_all('a')
                for link in links:
                    href = link.get('href')

                    #Aqui, em comparação com o código original, eu encontrei problemas. Isso acontece porque os links do Cern vieram relativos, com alguns códigos #, sem /hypertext/ na frente ou que mandassem pra links externos. Por isso tive que tratar cada um
                    if href: 
                        #tirando os códigos #, como o Status.html#35 ou o Status.html#37 que encontrei ao escanear a página principal
                        href = href.strip().split('#')[0]
                        if not href: #se não for um link at all
                            continue

                        #Evitando que o Crawler siga links externos
                        if "://" in href or href.startswith("//") or href.startswith("news:") or href.startswith("telnet:"): #eu precisei trocar essa linha inteira pois o crawler ficava saindo do escopo do site. Agora, ele irá ignorar TUDO que envolver links externos. Ele achou diversos protocolos fora o http, tipo gopher, por isso precisei fazer esse tratamento
                            continue

                        if href.startswith("/"):
                            pass

                        else: #Se o link for relativo, tipo o Help.html, sem a barra de início, ou tiver que voltar uma parte, tipo .. (indicando retorno para o diretório anterior)
                           #Preciso achar o diretório que estou, logo vou tirar o arquivo atual
                           href = link_atual.rsplit('/', 1)[0] + "/" + href #voltando a barra que retirei. Se fosse o inicial, seria como tirar o "TheProject.html" de "/hypertext/WWW/TheProject.html"

                           #Agora vou retirar os /../ (se houver) e ir voltando no diretório
                           while '/../' in href:
                                antes, depois = href.split('/../', 1) #Imagine o link info.cern.ch/hypertext/WWW/../DataSources/Top.html. Separei em /hypertext/WWW + /../ + DataSources/Top.html
                                antes = antes.rsplit('/', 1)[0] #Agora eu retirei o WWW de /hypertext/WWW: /hypertext + / + WWW e escolhi o primeiro
                                href = antes + '/' + depois #agora eu montei /hypertext/DataSources/Top.html, que é o link certo

                        if href.startswith("/hypertext/WWW/") and href not in visitados: #precisei limitar a busca porque o DataSources é MUITO GRANDE e MUITO ANTIGO, meu Crawler não terminava nunca pois é um repositório gigantesco :(
                            fila.append(href)        
  

        except Exception as erro:
            print(f"Erro ao acessar página {link_atual}: {erro}") 

    file.write(f"Fim do processamento! O Crawler visitou {paginas_visitadas} páginas!")

print("Web Crawler terminou de Crawl-ar! Verifique o arquivo \"crawlerLog.txt\" para checar todas as páginas encontradas.")