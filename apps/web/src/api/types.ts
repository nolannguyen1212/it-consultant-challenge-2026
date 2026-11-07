import type { components as LookoutComponents } from './lookout.generated.ts'
import type { components as SimulatorComponents } from './simulator.generated.ts'

type Schemas = LookoutComponents['schemas']

export type Country = Schemas['MarketSchema']['country']
export type Market = Schemas['MarketSchema']
export type Store = Schemas['StoreSchema']
export type Status = Schemas['StatusSchema']
export type Flag = Schemas['FlagSchema']
export type TimelineEvent = Schemas['EventSchema']
export type OrderLine = Schemas['LineSchema']
export type OrderSummary = Schemas['OrderSummarySchema']
export type OrderDetail = Schemas['OrderDetailSchema']
export type TaskSummary = Schemas['TaskSummarySchema']
export type TaskDetail = Schemas['TaskSchema']
export type TaskStatus = TaskSummary['status']
export type PlanContent = Schemas['PlanContentSchema']
export type PlanType = PlanContent['type']
export type PlanRequest = Schemas['PlanRequest']
export type Message = Schemas['MessageSchema']
export type Email = Schemas['EmailSchema']
export type EmailCheck = Schemas['CheckSchema']
export type ReviewRequest = Schemas['ReviewRequest']
export type Kpis = Schemas['KpisSchema']
export type Ratio = Schemas['RatioSchema']
export type NotCaughtEarly = Schemas['NotCaughtEarlySchema']
export type Overview = Schemas['OverviewSchema']
export type StoreOverview = Schemas['StoreOverviewSchema']
export type Quarantined = Schemas['QuarantineSchema']
export type RuleId = Flag['ruleId']
export type EventSource = TimelineEvent['source']
export type ReviewAction = 'approve' | 'correct' | 'reject'

type SimulatorSchemas = SimulatorComponents['schemas']

export type SimulatorState = SimulatorSchemas['SimulatorSchema']
export type Speed = SimulatorState['speed']
