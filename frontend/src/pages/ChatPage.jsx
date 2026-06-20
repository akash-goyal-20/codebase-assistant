import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { listRepos } from '../api/client';
import Sidebar from '../components/Sidebar';
import ChatInterface from '../components/ChatInterface';
import './ChatPage.css';

export default function ChatPage() {
  const { repoId } = useParams();
  const [repoName, setRepoName]     = useState('');
  const [totalChunks, setTotalChunks] = useState(0);

  useEffect(() => {
    listRepos().then(res => {
      const repo = res.data.repos?.find(r => r.repo_id === repoId);
      if (repo) {
        setRepoName(repo.repo_name || repo.repo_id);
        setTotalChunks(repo.total_chunks || 0);
        document.title = `${repo.repo_name || repoId} · CodebaseAI`;
      } else {
        document.title = `${repoId} · CodebaseAI`;
      }
    }).catch(() => {
      setRepoName(repoId);
      document.title = `${repoId} · CodebaseAI`;
    });
  }, [repoId]);

  return (
    <div className="chat-page-container">
      <Sidebar currentRepoId={repoId} />
      <div className="chat-page-main">
        <ChatInterface repoId={repoId} repoName={repoName} totalChunks={totalChunks} />
      </div>
    </div>
  );
}

