// Registries: how storyboards find their building blocks. Add your own with registerProp / registerEnv / registerFx / registerScene.
import type { ComponentType } from 'react';
import type { Look } from './types';

export interface PropComp { (p: { p: any; t: number; dur: number; look: Look }): any }
export interface EnvComp { (p: { e: any; t: number; look: Look }): any }
export interface FxComp { (p: { f: any; t: number; dur: number; look: Look }): any }

export const PROPS: Record<string, PropComp> = {};
export const ENVS: Record<string, EnvComp> = {};
export const FX: Record<string, FxComp> = {};
export const SCENES: Record<string, ComponentType<{ t: number; dur: number; look: Look; data: any }>> = {};

export const registerProp = (name: string, c: PropComp) => { PROPS[name] = c; };
export const registerEnv = (name: string, c: EnvComp) => { ENVS[name] = c; };
export const registerFx = (name: string, c: FxComp) => { FX[name] = c; };
export const registerScene = (name: string, c: ComponentType<{ t: number; dur: number; look: Look; data: any }>) => { SCENES[name] = c; };
