import magician from './assets/cards/magician.webp'
import star from './assets/cards/star.webp'
import moon from './assets/cards/moon.webp'
import sun from './assets/cards/sun.webp'

export type CardType = 0 | 1 | 2 | 3
export interface Card { type: CardType }

export const faces = {
  0: { image: magician, name: '魔术师' },
  1: { image: star, name: '星星' },
  2: { image: moon, name: '月亮' },
  3: { image: sun, name: '太阳' },
} as const

export interface Player {
  id: string
  is_ready: boolean | null
  is_agent?: boolean
}

export interface Seat extends Player {
  alive: boolean
  count: number
  pulls: number
}

export interface Round {
  number: number
  hand: Card[]
  target: CardType | null
  turn: string
  lastPlayer: string
  lastCount: number
  total: number
  deadline: number
}

export interface RoundIntro {
  number: number
  target: CardType
  handCount: number
}

export interface ChatMessage {
  player_id: string
  content: string
}

export interface WorldPlayer {
  id: string
  status: 'idle' | 'in_room' | 'playing'
}

export interface Reveal {
  round: number
  challenger: string
  accused: string
  target: CardType | null
  cards: Card[]
  lied: boolean
  loser: string
  pulls: number
  eliminated: boolean
  next: string
}

export interface PlayerSnapshot {
  id: string
  is_alive: boolean | null
  is_ready: boolean | null
  hand_count: number
  pulls: number
}

export interface RoomSnapshot {
  room_id: string | null
  owner_id: string | null
  is_start: boolean
  current_turn: string | null
  last_player: string | null
  target_type: CardType | null
  turn_deadline: number | null
  last_count: number
  turn: number | null
  players: PlayerSnapshot[]
  seat_order: string[]
}

export type RoomAction = 'create_room' | 'join_room' | 'ready_game' | 'start_game'
  | 'leave_room' | 'play_cards' | 'challenge' | 'chat' | 'world_chat' | 'add_agent'

type NextTurn = { current_turn: string; turn_deadline: number }
export type ServerEvent =
  | { type: 'error'; message: string }
  | { type: 'create_room'; room_id: string }
  | { type: 'join_room'; room_id: string; player_list: Player[] }
  | { type: 'ready_game'; player_id: string; player_list: Player[] }
  | { type: 'leave_room'; player_id: string; player_list?: Player[] }
  | ({ type: 'start_game'; seat_order: string[]; current_cards: Card[]; target_type: CardType; turn: number } & NextTurn)
  | ({ type: 'new_turn'; current_cards: Card[]; target_type: CardType; turn: number; hand_count: number } & NextTurn)
  | ({ type: 'play_cards'; player_id: string } & ({card: Card[]} | {card_count: number}) & NextTurn)
  | ({ type: 'challenge'; player_id: string; result: boolean; really_cards: Card[]; judge_result: boolean } & NextTurn)
  | { type: 'game_over'; winner_id: string }
  | ({ type: 'chat' | 'world_chat' } & ChatMessage)
  | { type: 'snapshot'; snapshot: RoomSnapshot; current_cards: Card[] | null }
