import { render, screen } from '@testing-library/react';
import App from './App';

jest.mock('./ConsoleApp', () => ({ default: () => <div>Console route</div> }));

test('a direct collaboration inbox link opens the console', () => {
  window.history.replaceState(null, '', '/creator/collaborations');
  render(<App />);
  expect(screen.getByText('Console route')).toBeInTheDocument();
});
