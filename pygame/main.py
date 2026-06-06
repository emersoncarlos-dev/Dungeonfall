import pygame
import os
import random
import json

pygame.init()
pygame.mixer.init()

info = pygame.display.Info()
largura, altura = info.current_w, info.current_h
tela = pygame.display.set_mode((largura, altura), pygame.FULLSCREEN)
pygame.display.set_caption("DUNGEONFALL")

BRANCO, VERDE, VERMELHO = (255, 255, 255), (57, 255, 20), (255, 49, 49)
AMARELO, AZUL, PRETO, ROXO = (255, 255, 51), (0, 255, 255), (0, 0, 0), (188, 19, 254)
# Cores do painel arredondado
COR_PEDRA = (100, 90, 80)
COR_BORDA_PEDRA = (200, 180, 160)

caminho_dir = os.path.dirname(__file__)
caminho_assets = os.path.join(caminho_dir, "assets")
caminho_recordes = os.path.join(caminho_dir, "recordes.json")

def carregar_logo_do_zero(largura_tela):
    try:
        path = os.path.join(caminho_assets, "logo_dungeonfall.png")
        img = pygame.image.load(path).convert()
        img.set_colorkey(PRETO)
        img_final = img.convert_alpha()
        orig_w, orig_h = img_final.get_size()
        alvo_w = int(largura_tela * 0.45)
        alvo_h = int((alvo_w * orig_h) / orig_w)
        return pygame.transform.scale(img_final, (alvo_w, alvo_h))
    except: return None

def carregar_imagem(nome, tamanho=None):
    try:
        img = pygame.image.load(os.path.join(caminho_assets, nome)).convert_alpha()
        return pygame.transform.scale(img, tamanho) if tamanho else img
    except:
        surf = pygame.Surface(tamanho if tamanho else (50, 50))
        surf.fill(ROXO)
        return surf

img_logo_dungeonfall = carregar_logo_do_zero(largura)

def desenhar_texto(surface, texto, fonte, cor, x, y, centralizado=False):
    text_surf = fonte.render(texto, True, cor)
    rect = text_surf.get_rect(center=(x, y)) if centralizado else text_surf.get_rect(topleft=(x, y))
    sombra = fonte.render(texto, True, PRETO)
    surface.blit(sombra, (rect.x + 2, rect.y + 2))
    surface.blit(text_surf, rect)

def carregar_recordes():
    if os.path.exists(caminho_recordes):
        try:
            with open(caminho_recordes, "r") as f: return json.load(f)
        except: return []
    return []

def salvar_recordes(nome, pontos):
    recordes = carregar_recordes()
    recordes.append({"nome": nome.upper(), "pontuacao": pontos})
    recordes = sorted(recordes, key=lambda r: r["pontuacao"], reverse=True)[:5]
    with open(caminho_recordes, "w") as f: json.dump(recordes, f, indent=4)

img_menu = carregar_imagem("fundo.png", (largura, altura))
img_dungeon = carregar_imagem("Dungeon.jpg", (largura, altura))
img_bala = carregar_imagem("bala.png", (40, 60))
img_coracao = carregar_imagem("coracao.png", (40, 40))
sprites_jogador = [carregar_imagem(f"jogador_{i}.png", (120, 120)) for i in range(1, 5)]

imgs_inimigos = [
    carregar_imagem("inimigo1.png", (90, 90)),
    carregar_imagem("inimigo2.png", (90, 90)),
    carregar_imagem("inimigo3.png", (90, 90))
]

try:
    pygame.mixer.music.load(os.path.join(caminho_assets, "musica_fundo.mp3"))
    som_colisao = pygame.mixer.Sound(os.path.join(caminho_assets, "colisao.mp3"))
except: pass

class ParticulaSangue:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-5, 5)
        self.vida = 255
        self.tamanho = random.randint(3, 7)

    def atualizar(self):
        self.x += self.vx
        self.y += self.vy
        self.vida -= 10
        return self.vida > 0

    def desenhar(self, surface):
        s = pygame.Surface((self.tamanho * 2, self.tamanho * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (150, 0, 0, self.vida), (self.tamanho, self.tamanho), self.tamanho)
        surface.blit(s, (self.x, self.y))

class Botao:
    def __init__(self, x, y, w, h, texto):
        self.rect = pygame.Rect(x, y, w, h)
        self.texto = texto
        self.fonte = pygame.font.SysFont("Arial", 28, bold=True)

    def desenhar(self, surface):
        # Estilo fixo baseado na cor de pedra
        pygame.draw.rect(surface, COR_PEDRA, self.rect, border_radius=20)
        pygame.draw.rect(surface, COR_BORDA_PEDRA, self.rect, width=3, border_radius=20)
        
        txt_surf = self.fonte.render(self.texto, True, BRANCO)
        surface.blit(txt_surf, txt_surf.get_rect(center=self.rect.center))

    def clicado(self, evento):
        return evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1 and self.rect.collidepoint(evento.pos)

class Jogador:
    def __init__(self):
        self.tam = 120
        self.x, self.y = largura // 2 - 60, altura - 180
        self.vel = 12
        self.sprite_idx, self.anim_timer = 0, 0

    def mover(self, teclas):
        dx = dy = 0
        if teclas[pygame.K_LEFT] and self.x > 0: dx = -self.vel
        if teclas[pygame.K_RIGHT] and self.x < largura - self.tam: dx = self.vel
        if teclas[pygame.K_UP] and self.y > 0: dy = -self.vel
        if teclas[pygame.K_DOWN] and self.y < altura - self.tam: dy = self.vel
        self.x += dx; self.y += dy
        if dx != 0 or dy != 0:
            self.anim_timer += 1
            if self.anim_timer > 5:
                self.sprite_idx = (self.sprite_idx + 1) % 4
                self.anim_timer = 0

    def desenhar(self, surface):
        surface.blit(sprites_jogador[self.sprite_idx], (self.x, self.y))

class Jogo:
    def __init__(self):
        self.jogador = Jogador()
        self.inimigos = []
        for _ in range(7): self.gerar_inimigo()
        self.balas, self.sangue = [], []
        self.pontos, self.vidas = 0, 3
        self.fundo_y, self.vel_chao = 0, 4
        self.tiro_timer = 0
        self.pausado = False
        self.fonte_hud = pygame.font.SysFont("Impact", 35)
        # O botão pause continua como era
        self.btn_pause = Botao(largura - 150, 30, 120, 45, "PAUSE")
        # Ajuste temporário para o btn_pause funcionar com a nova classe Botao
        self.btn_pause.cor_base = ROXO

    def gerar_inimigo(self, reset=False):
        rect = pygame.Rect(random.randint(0, largura-90), random.randint(-900, -100), 80, 80)
        img = random.choice(imgs_inimigos)
        vel = random.uniform(5, 8)
        if reset: return {"rect": rect, "img": img, "vel": vel}
        self.inimigos.append({"rect": rect, "img": img, "vel": vel})

    def gerar_sangue(self, x, y):
        for _ in range(15): self.sangue.append(ParticulaSangue(x, y))

    def atualizar(self):
        if self.pausado: return "JOGANDO"
        self.fundo_y = (self.fundo_y + self.vel_chao) % altura
        agora = pygame.time.get_ticks()
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_SPACE] and agora - self.tiro_timer > 250:
            self.balas.append(pygame.Rect(self.jogador.x + 53, self.jogador.y, 15, 30))
            self.tiro_timer = agora
        self.jogador.mover(teclas)
        p_rect = pygame.Rect(self.jogador.x + 25, self.jogador.y + 25, 70, 70)
        self.sangue = [p for p in self.sangue if p.atualizar()]
        for b in self.balas[:]:
            b.y -= 15
            if b.y < -50: self.balas.remove(b)
        for i in self.inimigos:
            i["rect"].y += i["vel"]
            if p_rect.colliderect(i["rect"]):
                self.vidas -= 1
                self.gerar_sangue(i["rect"].centerx, i["rect"].centery)
                try: som_colisao.play()
                except: pass
                i.update(self.gerar_inimigo(reset=True))
                if self.vidas <= 0: return "GAMEOVER"
            if i["rect"].y > altura:
                i.update(self.gerar_inimigo(reset=True))
                self.pontos += 1
            for b in self.balas[:]:
                if b.colliderect(i["rect"]):
                    self.pontos += 10
                    self.gerar_sangue(i["rect"].centerx, i["rect"].centery)
                    if b in self.balas: self.balas.remove(b)
                    i.update(self.gerar_inimigo(reset=True))
                    break
        return "JOGANDO"

    def desenhar(self, surface):
        surface.blit(img_dungeon, (0, self.fundo_y))
        surface.blit(img_dungeon, (0, self.fundo_y - altura))
        for p in self.sangue: p.desenhar(surface)
        for b in self.balas: surface.blit(img_bala, b)
        for i in self.inimigos: surface.blit(i["img"], i["rect"])
        self.jogador.desenhar(surface)
        desenhar_texto(surface, f"SCORE: {self.pontos}", self.fonte_hud, VERDE, 30, 20)
        for v in range(self.vidas): surface.blit(img_coracao, (30 + (v * 50), 70))
        self.btn_pause.desenhar(surface)
        if self.pausado: desenhar_texto(surface, "PAUSADO", self.fonte_hud, AMARELO, largura//2, altura//2, True)

def tela_input(pontos):
    nome, fonte = "", pygame.font.SysFont("Impact", 60)
    pygame.event.clear()
    while True:
        tela.fill(PRETO)
        desenhar_texto(tela, f"PONTUAÇÃO: {pontos}", fonte, AMARELO, largura//2, altura//3, True)
        desenhar_texto(tela, f"NOME: {nome}_", fonte, VERDE, largura//2, altura//2, True)
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN: return nome if nome else "PLAYER"
                elif e.key == pygame.K_BACKSPACE: nome = nome[:-1]
                elif len(nome) < 10 and e.unicode.isalnum(): nome += e.unicode.upper()

def menu_principal():
    try: pygame.mixer.music.play(-1)
    except: pass
    f_rec = pygame.font.SysFont("Arial", 28, bold=True)
    btn_start = Botao(largura//2 - 125, altura//2 - 100, 250, 80, "INICIAR")
    btn_sair = Botao(largura//2 - 125, altura//2 + 10, 250, 80, "SAIR")

    while True:
        tela.blit(img_menu, (0, 0))
        
        if img_logo_dungeonfall:
            logo_rect = img_logo_dungeonfall.get_rect(center=(largura // 2, 180))
            fundo_rect = logo_rect.inflate(40, 20)
            pygame.draw.rect(tela, COR_PEDRA, fundo_rect, border_radius=30)
            pygame.draw.rect(tela, COR_BORDA_PEDRA, fundo_rect, width=3, border_radius=30)
            tela.blit(img_logo_dungeonfall, logo_rect)

        btn_start.desenhar(tela)
        btn_sair.desenhar(tela)
        
        recordes = carregar_recordes()
        # Aumentei a constante para mover o ranking para baixo (afastando do botão SAIR)
        y_ranking = altura - 230 
        
        desenhar_texto(tela, "TOP 5 RANKING", f_rec, AMARELO, largura//2, y_ranking, True)
        for i, r in enumerate(recordes):
            desenhar_texto(tela, f"{i+1}. {r['nome']} - {r['pontuacao']}", f_rec, BRANCO, largura//2, y_ranking + 40 + i*35, True)

        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: pygame.quit(); exit()
            if btn_start.clicado(e): return
            if btn_sair.clicado(e): pygame.quit(); exit()

def main():
    while True:
        menu_principal()
        jogo, clock = Jogo(), pygame.time.Clock()
        rodando = True
        while rodando:
            for e in pygame.event.get():
                if e.type == pygame.QUIT: pygame.quit(); exit()
                if e.type == pygame.KEYDOWN and e.key == pygame.K_p: jogo.pausado = not jogo.pausado
                # Acesso ao clique do botão pause mantido
                if jogo.btn_pause.clicado(e): jogo.pausado = not jogo.pausado

            status = jogo.atualizar()
            if status == "GAMEOVER":
                pygame.time.delay(500)
                recs = carregar_recordes()
                if len(recs) < 5 or jogo.pontos > (recs[-1]["pontuacao"] if recs else 0):
                    nome = tela_input(jogo.pontos)
                    salvar_recordes(nome, jogo.pontos)
                rodando = False
            
            jogo.desenhar(tela)
            pygame.display.flip()
            clock.tick(60)

if __name__ == "__main__":
    main()