export default function Home() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-16">
        <h1 className="text-5xl font-bold text-gray-900 mb-4">
          Welcome to BankPilot
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          AI-powered loan application platform
        </p>
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h2 className="text-2xl font-semibold mb-4">Status</h2>
          <p className="text-green-600">Frontend setup complete</p>
          <p className="text-green-600">Backend setup complete</p>
          <p className="text-gray-500">Database setup pending</p>
        </div>
      </div>
    </div>
  );
}
