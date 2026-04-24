import pygame
from pygame.locals import *
from pygame.sprite import Sprite, Group
from pygame import Surface

from random import shuffle
from enum import Enum
import time

# ---------- card.py ----------
class CardSuit(Enum):
    DIAMONDS = 1
    SPADES = 2
    HEARTS = 3
    CLUBS = 4

class CardAssets():
    @staticmethod
    def load_assets(card_back, scale):
        CardAssets.scale = scale
        CardAssets.assets = []
        for i in range(0, 4):
            CardAssets.assets.append([])
            for j in range(0, 13):
                CardAssets.assets[i].append(CardAssets.scale_surface(CardAssets.load_card_asset(i + 1, j + 1)))
        CardAssets.back_asset = CardAssets.scale_surface(pygame.image.load("assets/cards/cardBack_" + card_back + ".png").convert_alpha())
        CardAssets.pile_asset = CardAssets.scale_surface(pygame.image.load("assets/cards/panel.png").convert_alpha())
        CardAssets.card_width = CardAssets.back_asset.get_width()
        CardAssets.card_height = CardAssets.back_asset.get_height()

    @staticmethod
    def load_card_asset(suit, value):
        new_suit = ""
        if suit == CardSuit.DIAMONDS.value:
            new_suit = "Diamonds"
        elif suit == CardSuit.SPADES.value:
            new_suit = "Spades"
        elif suit == CardSuit.HEARTS.value:
            new_suit = "Hearts"
        elif suit == CardSuit.CLUBS.value:
            new_suit = "Clubs"
        return pygame.image.load("assets/cards/card" + new_suit + str(value) + ".png").convert_alpha()

    @staticmethod
    def scale_surface(surface):
        return pygame.transform.smoothscale(surface,
            (int(surface.get_width() * CardAssets.scale),
             int(surface.get_height() * CardAssets.scale)))

    @staticmethod
    def get_card_asset(suit, value, visible):
        if not visible:
            return CardAssets.back_asset
        else:
            return CardAssets.assets[suit.value - 1][value - 1]

class Card(Sprite):
    @staticmethod
    def is_valid_tableau_append(tableau_cards, new_card):
        if not tableau_cards:
            if new_card.value == 13:
                return True
        elif (abs(tableau_cards[-1].suit.value - new_card.suit.value) % 2 != 0 and
               tableau_cards[-1].value - 1 == new_card.value):
            return True
        return False

    def __init__(self, suit, value, visible, pos=(0, 0)):
        Sprite.__init__(self)
        self.suit = suit
        self.value = value
        self.visible = visible
        self.image = CardAssets.get_card_asset(self.suit, self.value, self.visible)
        self.rect = Rect(pos[0], pos[1], self.image.get_width(), self.image.get_height())
        self.moving = False
        self.last = pos

    def unhide(self):
        self.visible = True
        self.update_image()

    def hide(self):
        self.visible = False
        self.update_image()

    def update_image(self):
        self.image = CardAssets.get_card_asset(self.suit, self.value, self.visible)

    def set_pos(self, pos):
        self.rect.x = pos[0]
        self.rect.y = pos[1]


# ---------- cardpile.py ----------
class TableauPile(Group):
    def __init__(self, rect, image, card_spacing=30):
        Group.__init__(self)
        self.rect = rect
        self.image = image
        self.spacing = card_spacing

    def add_card(self, card):
        if not card.visible:
            if self.sprites():
                self.sprites()[-1].hide()
            card.unhide()
        card.rect.x = self.rect.x
        card.rect.y = self.rect.y + self.spacing * len(self.sprites())
        if self.sprites():
            self.rect.height += self.spacing
        self.add(card)

    def remove_card(self, card):
        self.remove(card)
        if self.sprites():
            self.rect.height -= self.spacing

    def collidepoint(self, point):
        return self.rect.collidepoint(point)

    def start_drag(self, mouse_pos):
        card_start = None
        for sprite in reversed(self.sprites()):
            if sprite.rect.collidepoint(mouse_pos) and sprite.visible:
                card_start = sprite
                break
        card_drag_list = []
        if card_start:
            index = self.sprites().index(card_start)
            card_drag_list = self.sprites()[index:]
            for card_sprite in card_drag_list:
                self.remove_card(card_sprite)
        return card_drag_list

    def end_drag(self):
        if self.sprites():
            self.sprites()[-1].unhide()

    def draw(self, surf):
        if not self.sprites():
            surf.blit(self.image, (self.rect.x, self.rect.y))
        Group.draw(self, surf)

    def drop(self, cards):
        if Card.is_valid_tableau_append(self.sprites(), cards[0]):
            for card in cards:
                self.add_card(card)
            return True
        return False

class FoundationPile(Group):
    def __init__(self, rect, image):
        Group.__init__(self)
        self.rect = rect
        self.image = image
        self.suit = None

    def add_card(self, card):
        card.rect.x = self.rect.x
        card.rect.y = self.rect.y
        Group.add(self, card)

    def collidepoint(self, pos):
        return self.rect.collidepoint(pos)

    def start_drag(self, mouse_pos):
        if self.sprites() and self.collidepoint(mouse_pos):
            card = self.sprites()[-1]
            self.remove(card)
            return [card]
        return []

    def end_drag(self):
        return

    def drop(self, card):
        can_drop = False
        if not self.sprites() and card.value == 1:
            self.suit = card.suit
            can_drop = True
        elif self.suit == card.suit and self.sprites()[-1].value + 1 == card.value:
            can_drop = True
        if can_drop:
            self.add_card(card)
        return can_drop

    def draw(self, surf):
        if not self.sprites():
            surf.blit(self.image, (self.rect.x, self.rect.y))
        else:
            surf.blit(self.sprites()[-1].image, (self.rect.x, self.rect.y))

class StockPile(Group):
    def __init__(self, rect, image):
        Group.__init__(self)
        self.rect = rect
        self.image = image

    def collidepoint(self, point):
        return self.rect.collidepoint(point)

    def add_card(self, card):
        card.rect.x = self.rect.x
        card.rect.y = self.rect.y
        Group.add(self, card)

    def get_cards(self):
        card = self.sprites()[0]
        self.remove(card)
        return [card]

    def is_empty(self):
        return not self.sprites()

    def draw(self, surf):
        if not self.sprites():
            surf.blit(self.image, (self.rect.x, self.rect.y))
        else:
            surf.blit(self.sprites()[0].image, (self.rect.x, self.rect.y))

class WastePile(Group):
    def __init__(self, rect, card_spacing):
        Group.__init__(self)
        self.rect = rect
        self.spacing = card_spacing

    def collidepoint(self, point):
        if self.sprites():
            return self.sprites()[-1].rect.collidepoint(point)
        return False

    def add_card(self, card):
        Group.add(self, card)
        self.update_cards_pos()

    def update_cards_pos(self):
        i = 0
        for card in self.sprites()[-3:]:
            card.rect.x = self.rect.x + self.spacing * i
            card.rect.y = self.rect.y
            i += 1

    def get_cards(self):
        cards = []
        for card in self.sprites():
            cards.append(card)
            self.remove(card)
        return cards

    def start_drag(self, mouse_pos):
        if self.sprites() and self.collidepoint(mouse_pos):
            card = self.sprites()[-1]
            self.remove(card)
            return [card]
        return []

    def end_drag(self):
        self.update_cards_pos()

    def draw(self, surf):
        for card in self.sprites()[-3:]:
            surf.blit(card.image, card.rect)


# ---------- game.py ----------
class GameState(Enum):
    MENU = 1
    GAME = 2
    GAME_OVER = 3

class Solitaire:
    def __init__(self, spacing, tableau_spacing):
        pygame.init()
        self.spacing = spacing
        self.tableau_spacing = tableau_spacing
        self.screen = None
        self.background = None
        self.game_state = GameState.MENU
        self.should_quit = False

        self.font = pygame.font.SysFont("Arial", 24)
        self.small_font = pygame.font.SysFont("Arial", 18)

        self.start_button_rect = None
        self.restart_button_rect = None
        self.hint_button_rect = None
        self.play_again_button_rect = None

        self.stock = None
        self.waste = None
        self.foundations = []
        self.tableaus = []
        self.dragged_cards = []
        self.dragged_cards_pile = None

        # Для корректного перетаскивания
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.drag_initial_positions = []  # исходные позиции карт (относительно первой)

        self.hint_card = None
        self.hint_timer = 0.0
        self.hint_start_time = 0

        self.init_display()
        self.init_game_objects()

    def init_display(self):
        pygame.display.set_mode((1, 1))
        CardAssets.load_assets("red3", 0.7)
        card_width = CardAssets.card_width
        card_height = CardAssets.card_height
        width = 8 * self.spacing + 7 * int(card_width)
        height = 2 * self.spacing + int(card_height) + 600
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Solitaire")
        self.background = Surface(self.screen.get_size())
        self.background = self.background.convert()
        self.background.fill((66, 163, 78))

        self.restart_button_rect = Rect(width - 120, height - 40, 100, 30)
        self.hint_button_rect = Rect(width - 230, height - 40, 100, 30)
        self.play_again_button_rect = Rect(width // 2 - 80, height // 2 + 50, 160, 40)
        self.start_button_rect = Rect(width // 2 - 80, height // 2, 160, 40)

    def init_game_objects(self):
        card_width = CardAssets.card_width
        card_height = CardAssets.card_height

        cards = []
        for suit in CardSuit:
            for value in range(1, 14):
                cards.append(Card(suit, value, False))
        shuffle(cards)

        self.stock = StockPile(Rect(self.spacing, self.spacing, card_width, card_height), CardAssets.pile_asset)
        self.waste = WastePile(Rect(2 * self.spacing + card_width, self.spacing, card_width, card_height), (card_width + self.spacing) / 4)

        self.foundations = []
        for i in range(4):
            foundation_rect = Rect(4 * self.spacing + 3 * card_width + (self.spacing + card_width) * i, self.spacing, card_width, card_height)
            self.foundations.append(FoundationPile(foundation_rect, CardAssets.pile_asset))

        self.tableaus = []
        index = 0
        for i in range(7):
            tableau_rect = Rect(self.spacing + (self.spacing + card_width) * i, 2 * self.spacing + card_height, card_width, card_height)
            self.tableaus.append(TableauPile(tableau_rect, CardAssets.pile_asset, self.tableau_spacing))
            for j in range(i + 1):
                self.tableaus[i].add_card(cards[index])
                index += 1

        for i in range(28, 52):
            self.stock.add_card(cards[i])

        self.dragged_cards = []
        self.dragged_cards_pile = None
        self.hint_card = None
        self.hint_timer = 0.0

    def reset_game(self):
        self.init_game_objects()
        self.game_state = GameState.GAME

    def check_win(self):
        for foundation in self.foundations:
            if len(foundation.sprites()) != 13:
                return False
        return True

    # ----- Подсказка -----
    def find_hint(self):
        if self.waste.sprites():
            top_waste = self.waste.sprites()[-1]
            for tableau in self.tableaus:
                if Card.is_valid_tableau_append(tableau.sprites(), top_waste):
                    return (self.waste, [top_waste], tableau)
            for foundation in self.foundations:
                old_suit = foundation.suit
                if foundation.drop(top_waste):
                    foundation.suit = old_suit
                    return (self.waste, [top_waste], foundation)
        for tableau in self.tableaus:
            if tableau.sprites():
                top_card = tableau.sprites()[-1]
                if top_card.visible:
                    for foundation in self.foundations:
                        old_suit = foundation.suit
                        if foundation.drop(top_card):
                            foundation.suit = old_suit
                            return (tableau, [top_card], foundation)
        for i, src in enumerate(self.tableaus):
            if src.sprites():
                top_card = src.sprites()[-1]
                if top_card.visible:
                    for j, dst in enumerate(self.tableaus):
                        if i != j and Card.is_valid_tableau_append(dst.sprites(), top_card):
                            return (src, [top_card], dst)
        for foundation in self.foundations:
            if foundation.sprites():
                top_card = foundation.sprites()[-1]
                for tableau in self.tableaus:
                    if Card.is_valid_tableau_append(tableau.sprites(), top_card):
                        return (foundation, [top_card], tableau)
        return None

    def show_hint(self):
        hint = self.find_hint()
        if hint:
            source_pile, cards, target_pile = hint
            self.hint_card = cards[0]
            self.hint_timer = 3.0
            self.hint_start_time = time.time()
        else:
            print("Нет доступных ходов!")

    def update_hint_timer(self):
        if self.hint_card is not None:
            if time.time() - self.hint_start_time >= self.hint_timer:
                self.hint_card = None
                self.hint_timer = 0.0

    def draw_hint_glow(self, surf):
        if self.hint_card is not None and self.hint_card.visible:
            rect = self.hint_card.rect.inflate(10, 10)
            pygame.draw.rect(surf, (255, 255, 0), rect, 4)

    # ----- Основной цикл -----
    def update(self):
        self.update_hint_timer()
        for event in pygame.event.get():
            if event.type == QUIT:
                self.should_quit = True

            elif event.type == MOUSEBUTTONDOWN:
                if self.game_state == GameState.MENU:
                    if self.start_button_rect.collidepoint(event.pos):
                        self.reset_game()
                        self.game_state = GameState.GAME

                elif self.game_state == GameState.GAME:
                    if self.hint_button_rect.collidepoint(event.pos):
                        self.show_hint()
                        continue
                    if self.restart_button_rect.collidepoint(event.pos):
                        self.reset_game()
                        continue

                    if not self.dragged_cards:
                        # клик на сток
                        if self.stock.collidepoint(event.pos):
                            if not self.stock.is_empty():
                                cards_from_stock = self.stock.get_cards()
                                for card in cards_from_stock:
                                    card.unhide()
                                    self.waste.add_card(card)
                            else:
                                cards_from_waste = self.waste.get_cards()
                                for card in cards_from_waste:
                                    card.hide()
                                    self.stock.add_card(card)
                        else:
                            draggable = self.tableaus + self.foundations + [self.waste]
                            for pile in draggable:
                                if pile.collidepoint(event.pos):
                                    self.dragged_cards = pile.start_drag(event.pos)
                                    if self.dragged_cards:
                                        self.dragged_cards_pile = pile
                                        # Запоминаем смещение мыши относительно верхней левой карты
                                        first_card = self.dragged_cards[0]
                                        self.drag_offset_x = event.pos[0] - first_card.rect.x
                                        self.drag_offset_y = event.pos[1] - first_card.rect.y
                                        # Запоминаем первоначальные относительные позиции всех карт
                                        self.drag_initial_positions = []
                                        base_x = first_card.rect.x
                                        base_y = first_card.rect.y
                                        for card in self.dragged_cards:
                                            self.drag_initial_positions.append((card.rect.x - base_x, card.rect.y - base_y))
                                    break

                elif self.game_state == GameState.GAME_OVER:
                    if self.play_again_button_rect.collidepoint(event.pos):
                        self.reset_game()
                        self.game_state = GameState.GAME

            elif event.type == MOUSEMOTION and self.game_state == GameState.GAME and self.dragged_cards:
                # Перемещаем карты следом за мышью
                new_base_x = event.pos[0] - self.drag_offset_x
                new_base_y = event.pos[1] - self.drag_offset_y
                for i, card in enumerate(self.dragged_cards):
                    offset_x, offset_y = self.drag_initial_positions[i]
                    card.rect.x = new_base_x + offset_x
                    card.rect.y = new_base_y + offset_y

            elif event.type == MOUSEBUTTONUP and self.game_state == GameState.GAME:
                if self.dragged_cards:
                    dropped = False
                    for tableau in self.tableaus:
                        if tableau.collidepoint(event.pos):
                            if tableau.drop(self.dragged_cards):
                                dropped = True
                            break
                    if not dropped and len(self.dragged_cards) == 1:
                        for foundation in self.foundations:
                            if foundation.collidepoint(event.pos):
                                if foundation.drop(self.dragged_cards[0]):
                                    dropped = True
                                break
                    if not dropped:
                        for card in self.dragged_cards:
                            self.dragged_cards_pile.add_card(card)
                    self.dragged_cards = []
                    self.dragged_cards_pile.end_drag()
                    self.dragged_cards_pile = None
                    self.hint_card = None
                    self.hint_timer = 0.0
                    if self.check_win():
                        self.game_state = GameState.GAME_OVER

            elif event.type == KEYDOWN and self.game_state == GameState.GAME:
                if event.key == K_h:
                    self.show_hint()

        if self.game_state == GameState.GAME:
            self.stock.update()
            for tableau in self.tableaus:
                tableau.update()

    def render(self):
        self.screen.blit(self.background, (0, 0))
        if self.game_state == GameState.MENU:
            title = self.font.render("Solitaire", True, (255,255,255))
            title_rect = title.get_rect(center=(self.screen.get_width()//2, self.screen.get_height()//2 - 100))
            self.screen.blit(title, title_rect)
            pygame.draw.rect(self.screen, (0,128,0), self.start_button_rect)
            pygame.draw.rect(self.screen, (255,255,255), self.start_button_rect, 2)
            start_text = self.font.render("Start Game", True, (255,255,255))
            self.screen.blit(start_text, start_text.get_rect(center=self.start_button_rect.center))

        elif self.game_state == GameState.GAME:
            self.stock.draw(self.screen)
            self.waste.draw(self.screen)
            for foundation in self.foundations:
                foundation.draw(self.screen)
            for tableau in self.tableaus:
                tableau.draw(self.screen)
            for card in self.dragged_cards:
                self.screen.blit(card.image, card.rect)

            pygame.draw.rect(self.screen, (200,50,50), self.restart_button_rect)
            pygame.draw.rect(self.screen, (255,255,255), self.restart_button_rect, 2)
            restart_text = self.small_font.render("Заново", True, (255,255,255))
            self.screen.blit(restart_text, restart_text.get_rect(center=self.restart_button_rect.center))

            pygame.draw.rect(self.screen, (50,50,200), self.hint_button_rect)
            pygame.draw.rect(self.screen, (255,255,255), self.hint_button_rect, 2)
            hint_text = self.small_font.render("Подсказка", True, (255,255,255))
            self.screen.blit(hint_text, hint_text.get_rect(center=self.hint_button_rect.center))

            self.draw_hint_glow(self.screen)

        elif self.game_state == GameState.GAME_OVER:
            win_text = self.font.render("You Win!", True, (255,215,0))
            win_rect = win_text.get_rect(center=(self.screen.get_width()//2, self.screen.get_height()//2 - 50))
            self.screen.blit(win_text, win_rect)
            pygame.draw.rect(self.screen, (0,128,0), self.play_again_button_rect)
            pygame.draw.rect(self.screen, (255,255,255), self.play_again_button_rect, 2)
            again_text = self.font.render("Играть заново", True, (255,255,255))
            self.screen.blit(again_text, again_text.get_rect(center=self.play_again_button_rect.center))

        signature = self.small_font.render("Борщев Антон", True, (255,255,255))
        sig_rect = signature.get_rect(bottomright=(self.screen.get_width() - 20, self.screen.get_height() - 50))
        self.screen.blit(signature, sig_rect)

        pygame.display.flip()

    def run(self):
        clock = pygame.time.Clock()
        while not self.should_quit:
            self.update()
            self.render()
            clock.tick(60)
        pygame.quit()

# ---------- main.py ----------
def main():
    game = Solitaire(10, 40)
    game.run()

if __name__ == '__main__':
    main()