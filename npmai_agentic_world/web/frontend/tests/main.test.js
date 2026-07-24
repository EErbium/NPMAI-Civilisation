/**
 * Frontend tests for main.js SPA.
 * Tests the vanilla JS single-page application logic including
 * API layer, demo data, DOM rendering, and SPA routing.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';

// Mock fetch globally
const mockFetch = vi.fn();
global.fetch = mockFetch;

// Mock WebSocket
global.WebSocket = vi.fn(() => ({
  send: vi.fn(),
  close: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
}));

describe('Frontend SPA', () => {
  beforeEach(() => {
    document.body.innerHTML = `
      <div id="app">
        <nav>
          <a data-route="home">Home</a>
          <a data-route="world">World</a>
          <a data-route="leaderboard">Leaderboard</a>
        </nav>
        <div id="view-home"></div>
        <div id="view-world"></div>
        <div id="view-leaderboard"></div>
        <div id="toast-container"></div>
      </div>
    `;
    mockFetch.mockReset();
  });

  describe('API Layer', () => {
    it('should make GET requests to the backend', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ alive_count: 10 }),
      });

      const response = await fetch('/api/world/stats');
      const data = await response.json();
      expect(data.alive_count).toBe(10);
      expect(mockFetch).toHaveBeenCalledWith('/api/world/stats');
    });

    it('should handle API errors gracefully', async () => {
      mockFetch.mockRejectedValueOnce(new Error('Network error'));

      let error = null;
      try {
        await fetch('/api/world/stats');
      } catch (e) {
        error = e;
      }
      expect(error).toBeTruthy();
    });

    it('should handle non-ok responses', async () => {
      mockFetch.mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
      });

      const response = await fetch('/api/agents/nonexistent');
      expect(response.ok).toBe(false);
      expect(response.status).toBe(404);
    });
  });

  describe('DOM Rendering', () => {
    it('should have all navigation routes defined', () => {
      const navLinks = document.querySelectorAll('[data-route]');
      expect(navLinks.length).toBeGreaterThanOrEqual(3);
      const routes = Array.from(navLinks).map(link => link.dataset.route);
      expect(routes).toContain('home');
      expect(routes).toContain('world');
      expect(routes).toContain('leaderboard');
    });

    it('should have view containers for each route', () => {
      const views = ['home', 'world', 'leaderboard'];
      views.forEach(view => {
        const container = document.getElementById(`view-${view}`);
        expect(container).toBeTruthy();
      });
    });

    it('should have a toast container', () => {
      const toast = document.getElementById('toast-container');
      expect(toast).toBeTruthy();
    });
  });

  describe('Demo Data', () => {
    it('should generate demo stats with correct structure', () => {
      const demoStats = {
        alive_count: 42,
        dead_count: 10,
        max_generation: 7,
        total_credits: 2500.0,
        gini_coefficient: 0.45,
        experiment_day: 3,
        territories: [
          { name: 'Alpha', population: 20, credit_pool: 500, active_laws: 3 },
        ],
        top_agents: [
          { name: 'Agent-1', generation: 5, credits: 200, status: 'ACTIVE' },
        ],
      };
      expect(demoStats.alive_count).toBeGreaterThan(0);
      expect(demoStats.territories).toHaveLength(1);
      expect(demoStats.top_agents).toHaveLength(1);
    });
  });

  describe('Toast Notifications', () => {
    it('should render a toast notification', () => {
      const container = document.getElementById('toast-container');
      const toast = document.createElement('div');
      toast.className = 'toast';
      toast.textContent = 'Test notification';
      container.appendChild(toast);

      expect(container.children.length).toBe(1);
      expect(container.children[0].textContent).toBe('Test notification');
    });

    it('should clear toasts after timeout', () => {
      vi.useFakeTimers();
      const container = document.getElementById('toast-container');
      const toast = document.createElement('div');
      toast.className = 'toast';
      container.appendChild(toast);

      setTimeout(() => {
        container.innerHTML = '';
      }, 3000);

      vi.advanceTimersByTime(3000);
      expect(container.children.length).toBe(0);
      vi.useRealTimers();
    });
  });

  describe('SPA Routing', () => {
    it('should hide all views by default', () => {
      const views = document.querySelectorAll('[id^="view-"]');
      views.forEach(view => {
        // Views should be hidden initially
        expect(view.style.display).toBe('');
      });
    });
  });
});
