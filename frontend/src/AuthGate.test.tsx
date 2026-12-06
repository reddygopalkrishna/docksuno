// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom/vitest';
import AuthGate from './AuthGate';
import { getCsrfToken, request, setAuthSession, type AuthSession } from './api';

const session=():AuthSession=>({user:{id:'operator-17',username:'clerk.user',display_name:'Receiving Clerk',role:'operator'},csrf_token:'session-csrf-test',expires_at:new Date(Date.now()+3600000).toISOString()});
const json=(data:unknown,status=200)=>new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json'}});
const mount=()=>render(<AuthGate>{(value,logout)=><section><h1>{value.user.display_name}</h1><span>Private receipt</span><button onClick={()=>void logout()}>Sign out</button></section>}</AuthGate>);
beforeEach(()=>{setAuthSession(null);sessionStorage.clear();localStorage.clear()});
afterEach(()=>{cleanup();vi.unstubAllGlobals();setAuthSession(null)});

describe('named account authentication',()=>{
  it('requires sign-in and keeps credentials out of browser storage',async()=>{
    const calls:Array<{path:string;init?:RequestInit}>=[];
    vi.stubGlobal('fetch',vi.fn(async(path:string,init?:RequestInit)=>{calls.push({path,init});if(path.endsWith('/me'))return json({detail:'Sign in required'},401);if(path.endsWith('/login'))return json(session());return new Response(null,{status:204})}));
    mount();
    await screen.findByRole('heading',{name:'Sign in to DockSuno'});
    expect(screen.queryByText('Private receipt')).not.toBeInTheDocument();
    await userEvent.type(screen.getByLabelText('Username'),'clerk.user');await userEvent.type(screen.getByLabelText('Password'),'private-test-password');
    await userEvent.click(screen.getByRole('button',{name:'Sign in'}));
    expect(await screen.findByRole('heading',{name:'Receiving Clerk'})).toBeVisible();
    const login=calls.find(c=>c.path.endsWith('/login'))!;
    expect(JSON.parse(String(login.init?.body))).toEqual({username:'clerk.user',password:'private-test-password'});
    expect(login.init?.credentials).toBe('same-origin');
    expect(login.init?.headers).not.toHaveProperty('Authorization');
    expect(localStorage.length).toBe(0);expect(sessionStorage.length).toBe(0);
    expect(getCsrfToken()).toBe('session-csrf-test');
    await userEvent.click(screen.getByRole('button',{name:'Sign out'}));
    await screen.findByRole('heading',{name:'Sign in to DockSuno'});
    expect(calls.find(c=>c.path.endsWith('/logout'))?.init?.headers).toMatchObject({'X-CSRF-Token':'session-csrf-test'});
    expect(getCsrfToken()).toBe('');expect(screen.queryByText('Private receipt')).not.toBeInTheDocument();
  });

  it('shows rejected credentials without opening the workspace or retaining the password',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(path:string)=>json({detail:path.endsWith('/login')?'Username or password is incorrect':'Sign in required'},401)));
    mount();await screen.findByRole('heading',{name:'Sign in to DockSuno'});
    await userEvent.type(screen.getByLabelText('Username'),'wrong.user');await userEvent.type(screen.getByLabelText('Password'),'wrong-password');await userEvent.click(screen.getByRole('button',{name:'Sign in'}));
    expect(await screen.findByRole('alert')).toHaveTextContent('Username or password is incorrect');
    expect(screen.getByLabelText('Password')).toHaveValue('');expect(screen.queryByText('Private receipt')).not.toBeInTheDocument();
  });

  it('clears the visible workspace when a protected request reports session expiration',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(path:string)=>path.endsWith('/me')?json(session()):json({detail:'Session expired'},401)));
    mount();await screen.findByText('Private receipt');
    await act(async()=>{await expect(request('/receipts','','GET')).rejects.toMatchObject({status:401})});
    expect(await screen.findByRole('heading',{name:'Sign in to DockSuno'})).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('Your session has expired');expect(getCsrfToken()).toBe('');
  });

  it('does not replay a forbidden mutation or sign in as a different role',async()=>{
    const fetcher=vi.fn(async(path:string)=>path.endsWith('/me')?json(session()):json({detail:'Supervisor role required'},403));vi.stubGlobal('fetch',fetcher);
    mount();await screen.findByText('Private receipt');
    await expect(request('/receipts/r1/approve','','POST',{expected_revision:4})).rejects.toMatchObject({status:403});
    expect(fetcher.mock.calls.filter(call=>call[0].endsWith('/approve'))).toHaveLength(1);
    expect(screen.getByText('Private receipt')).toBeVisible();expect(getCsrfToken()).toBe('session-csrf-test');
  });

  it('expires an already-ended session without allowing a workspace action',async()=>{
    vi.stubGlobal('fetch',vi.fn(async()=>json({...session(),expires_at:new Date(Date.now()-1000).toISOString()})));
    mount();
    await waitFor(()=>expect(screen.getByRole('heading',{name:'Sign in to DockSuno'})).toBeVisible());
    expect(screen.queryByText('Private receipt')).not.toBeInTheDocument();
  });

  it('finishes local sign-out when the server session has already expired, without retrying',async()=>{
    const fetcher=vi.fn(async(path:string)=>path.endsWith('/me')?json(session()):json({detail:'Session expired'},401));
    vi.stubGlobal('fetch',fetcher);mount();await screen.findByText('Private receipt');
    await userEvent.click(screen.getByRole('button',{name:'Sign out'}));
    await screen.findByRole('heading',{name:'Sign in to DockSuno'});
    expect(getCsrfToken()).toBe('');expect(screen.queryByText('Private receipt')).not.toBeInTheDocument();
    expect(fetcher.mock.calls.filter(call=>call[0].endsWith('/logout'))).toHaveLength(1);
  });
});
