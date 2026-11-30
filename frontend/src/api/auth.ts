/**
 * Auth API service — register, login, logout, and password/email change.
 */

import { api } from './client';
import type {
  ChangeEmailRequest,
  ChangePasswordRequest,
  Token,
  User,
  UserCreate,
  UserLogin,
} from '../types';

export const authApi = {
  /** Register a new user and receive a JWT token. */
  register: async (data: UserCreate): Promise<Token> => {
    const response = await api.post<Token>('/auth/register', data);
    return response.data;
  },

  /** Log in with email + password and receive a JWT token. */
  login: async (data: UserLogin): Promise<Token> => {
    const response = await api.post<Token>('/auth/login', data);
    return response.data;
  },

  /** Revoke the current access token server-side. */
  logout: async (): Promise<void> => {
    await api.post('/auth/logout');
  },

  /**
   * Change the account password. All other sessions are invalidated
   * server-side; the response carries a fresh token for this session.
   */
  changePassword: async (data: ChangePasswordRequest): Promise<Token> => {
    const response = await api.post<Token>('/auth/change-password', data);
    return response.data;
  },

  /** Change the account email address (existing sessions stay valid). */
  changeEmail: async (data: ChangeEmailRequest): Promise<User> => {
    const response = await api.post<User>('/auth/change-email', data);
    return response.data;
  },
};
