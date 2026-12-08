import { Link } from 'react-router-dom';

const links = [
  { to: '/profile/create', title: 'Create Profile', desc: 'Tell us about yourself and your income.' },
  { to: '/loans/apply', title: 'Apply for a Loan', desc: 'Get AI-powered loan recommendations.' },
  { to: '/dashboard', title: 'Dashboard', desc: 'Track your applications.' },
];

export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-16">
        <h1 className="text-5xl font-bold text-gray-900 mb-4">Welcome to BankPilot</h1>
        <p className="text-xl text-gray-600 mb-8">AI-powered loan application platform</p>
        <div className="grid gap-4 md:grid-cols-3">
          {links.map((l) => (
            <Link
              key={l.to}
              to={l.to}
              className="bg-white rounded-lg shadow p-6 hover:shadow-lg transition"
            >
              <h2 className="text-xl font-semibold mb-2">{l.title}</h2>
              <p className="text-gray-600">{l.desc}</p>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
