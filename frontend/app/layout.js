import './globals.css';

export const metadata = {
  title: 'Match Predictor | Football match analysis',
  description: 'Explore a static club snapshot and predictions from a trained football classifier when verified artifacts are available.',
};

export default function RootLayout({ children }) {
  return <html lang="en"><body>{children}</body></html>;
}
