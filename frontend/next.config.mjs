const backend = process.env.FLASK_API_URL || 'http://127.0.0.1:5000';

export default {
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${backend}/api/:path*` }];
  },
};
