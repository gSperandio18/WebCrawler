import socket
from bs4 import BeautifulSoup

#1. definir host e porta a pegar
print("Obs: Ao informar o endereço, não inclua informações como \"https://\" ou a barra final do link")
host = input("Informe o endereço do host a ser Crawl-ado: ")
port = int(input("Agora a porta: "))

inicio = "/"
fila = [inicio] #fila de endereços a serem visitados
visitados = set() #fila de endereços JÁ visitados. set para evitar duplicatas

#criando meu log

caminho_log = "crawlerLog.txt"

with open(file=caminho_log, mode='w') as file:
    file.write("Log do Web Crawler:\n\n")

    #criando o loop de entrada de links e etc
    while fila:
        link_atual = fila.pop(0)

        if link_atual in visitados: #checando se esta página já não foi tratada pelo Crawler
            continue
    
        visitados.add(link_atual)

        print(f"Acessando {link_atual}...")

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as socketTCP: #abrindo o socket TCP para conectar no http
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
                                if novoLink.startswith("/") and novoLink not in visitados:
                                    fila.append(novoLink)
                                elif host in novoLink and novoLink not in visitados: #isso aqui é caso venha o link inteiro junto, tipo http://localhost/page1.html. Essa parte vai cortar isso pra /page1.html, por exemplo
                                    novoLinkTratado = novoLink.split(host)[-1]
                                    fila.append(novoLinkTratado)
                            

                        file.write("\n")
                            

                #Tratando o corpo e achando outros links com o Beautiful Soup obaaa
                soup = BeautifulSoup(corpo, 'html.parser')
                links = soup.find_all('a')
                for link in links:
                    href = link.get('href')
                    if href and href.startswith('/') and href not in visitados:
                        fila.append(href) #coloco na fila dos descobertos
  

        except Exception as erro:
            print(f"Erro ao acessar página {link_atual}: {erro}") 


print("Web Crawler terminou de Crawl-ar! Verifique o arquivo \"crawlerLog.txt\" para checar todas as páginas encontradas.")