pipeline {
    agent any
    
    environment {
        PYTHONDONTWRITEBYTECODE = '1'
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Build and Test') {
            steps {
                script {
                    // Build the docker image for testing
                    sh 'docker build -t listtodo-test .'
                    
                    // Run tests inside the container
                    // Using --rm to clean up the container after run
                    sh 'docker run --rm listtodo-test python manage.py test'
                }
            }
        }
    }
    
    post {
        always {
            // Clean up the image to save space
            sh 'docker rmi listtodo-test || true'
        }
    }
}
